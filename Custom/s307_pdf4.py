# s307_pdf.py
import re
import zlib

class PdfObject:
    """
    PDF의 간접 객체를 나타내는 헬퍼 클래스입니다.
    객체의 원본 내용과 함께, 자신을 찾은 파서(parser)에 대한 참조를 가집니다.
    이를 통해 .decode()와 같은 메소드 체이닝이 가능해집니다.
    """
    def __init__(self, obj_num, gen_num, body_bytes, parser_instance):
        self.obj_num = obj_num
        self.gen_num = gen_num
        self.body = body_bytes
        self._parser = parser_instance # s307_pdf 인스턴스에 대한 참조

    def __repr__(self):
        # 객체를 그냥 출력하면 원본 바이트 내용을 보여줍니다.
        return repr(self.body)

    def decode(self, tounicode_obj_num: int):
        """
        객체의 콘텐츠 스트림에서 ToUnicode 맵을 사용해 텍스트 부분만 해독하여
        전체 스트림을 다시 출력합니다.
        """
        print(f"\n--- 객체 {self.obj_num} {self.gen_num}의 텍스트 해독 시작 (해독표: 객체 {tounicode_obj_num}) ---")
        
        # 1. 해독표 파싱
        tounicode_map = self._parser._parse_tounicode_map(tounicode_obj_num)
        if not tounicode_map:
            print("오류: ToUnicode 맵을 파싱할 수 없습니다.")
            return

        # 2. 자신의 스트림 압축 해제
        decompressed_stream, is_stream = self._parser._decode_stream(self.body)
        if not is_stream:
            print("오류: 이 객체는 스트림이 아니므로 텍스트를 해독할 수 없습니다.")
            return

        # 3. re.sub와 콜백 함수를 사용하여 스트림 내 텍스트만 교체
        def replacer(match):
            byte_string = match.group(1) # (...) 안의 바이트 문자열
            decoded_word = ""
            for i in range(0, len(byte_string), 2):
                if i + 1 < len(byte_string):
                    char_code = int.from_bytes(byte_string[i:i+2], "big")
                    decoded_word += tounicode_map.get(char_code, '?')
            # (해독된_문자열)Tj 형태로 재구성하여 반환
            return b'(' + decoded_word.encode('utf-8') + b')Tj'

        # (...)Tj 패턴을 찾아 replacer 함수로 교체
        decoded_stream = re.sub(b"\\((.*?)\\)Tj", replacer, decompressed_stream)

        print(decoded_stream.decode('utf-8', 'ignore'))
        print(f"--- 객체 {self.obj_num} {self.gen_num}의 텍스트 해독 종료 ---")


class s307_pdf:
    """
    ISO 32000 표준에 기반하여 PDF의 구조를 단계별로 탐색하고 학습할 수 있도록 설계된
    대화형 PDF 파서입니다.
    """
    def __init__(self, pdf_path):
        print(f"'{pdf_path}' 파일을 로드합니다.")
        try:
            with open(pdf_path, "rb") as file: self.raw_pdf = file.read()
            print("파일 로드 완료.")
        except FileNotFoundError:
            print(f"오류: '{pdf_path}' 파일을 찾을 수 없습니다."); self.raw_pdf = None
        
        self.header = None
        self.startxref_offset = None
        self.xref = {}
        self.trailer = None
        self._tounicode_map_cache = {}

    def help(self):
        print("""
======================================================================
                  s307_pdf 라이브러리 최종 사용법
======================================================================
[1~4단계] 구조 분석 (파일의 뼈대 확인)
  - 실행: get_header(), get_startxref(), get_xref(), get_trailer()

[5단계] 객체 탐색 및 내용 확인
  - 설명: find_obj()는 PdfObject를 반환합니다. 객체를 print하면 원본 내용을,
          객체의 body 속성을 확인하면 순수 바이트 내용을 볼 수 있습니다.
  - 실행: page_content_obj = pdf_parser.find_obj(5, 0)
  - 확인: print(page_content_obj)

[6단계] 텍스트 스트림 해독 (객체 메소드 체이닝)
  - 설명: find_obj()로 찾은 스트림 객체에 .decode(해독표_객체번호)를
          연결하여 텍스트 부분만 해독된 전체 스트림을 출력합니다.
  - 실행: pdf_parser.find_obj(5, 0).decode(tounicode_obj_num=13)
======================================================================
        """)

    # --- 기본 파싱 함수들 (get_header, get_startxref, get_xref, get_trailer) ---
    def get_header(self):
        if not self.raw_pdf: return None
        header_match = re.search(b'%PDF-\\d\\.\\d', self.raw_pdf[:1024])
        if header_match: self.header = header_match.group(0).decode('ascii')
        return self.header

    def get_startxref(self):
        if not self.raw_pdf: return None
        startxref_keyword_pos = self.raw_pdf.rfind(b'startxref')
        if startxref_keyword_pos == -1: return None
        xref_offset_str = self.raw_pdf[startxref_keyword_pos + len(b'startxref'):].split(b'%%EOF')[0]
        self.startxref_offset = int(xref_offset_str.strip())
        return self.startxref_offset

    def get_xref(self):
        if self.startxref_offset is None: self.get_startxref()
        if self.startxref_offset is None: return None
        xref_table_raw = self.raw_pdf[self.startxref_offset:].split(b'trailer')[0]
        lines = xref_table_raw.strip().splitlines()
        current_obj_num = 0
        for line in lines[1:]:
            line = line.strip()
            if not line: continue
            parts = line.split()
            if len(parts) == 2 and all(p.isdigit() for p in parts):
                current_obj_num = int(parts[0])
            elif len(line) > 17:
                offset, gen, status = int(line[:10]), int(line[11:16]), line[17:18].decode('ascii', 'ignore')
                if status == 'n': self.xref[(current_obj_num, gen)] = offset
                current_obj_num += 1
        return self.xref

    def get_trailer(self):
        if self.startxref_offset is None: self.get_startxref()
        if self.startxref_offset is None: return None
        trailer_search_area = self.raw_pdf[self.startxref_offset:]
        trailer_start = trailer_search_area.find(b'trailer')
        if trailer_start == -1: return None
        dict_match = re.search(b'<<(.*?)>>', trailer_search_area[trailer_start:], re.DOTALL)
        if not dict_match: return None
        self.trailer = dict_match.group(1).strip()
        return self.trailer
        
    def find_obj(self, obj_num, gen_num=0):
        """
        [수정] 객체를 찾아 상세 내용을 출력하고, decode() 메소드를 가진 PdfObject로 반환합니다.
        """
        if not self.xref:
            # get_xref가 자동으로 호출되도록 개선
            print("xref 테이블을 먼저 로드합니다...")
            self.get_xref()
            if not self.xref:
                print("오류: xref 테이블을 로드할 수 없습니다.")
                return None

        if (obj_num, gen_num) not in self.xref:
            print(f"오류: 객체 ({obj_num}, {gen_num})를 xref 테이블에서 찾을 수 없습니다.")
            return None
        
        offset = self.xref[(obj_num, gen_num)]
        print(f"\n--- 객체 {obj_num} {gen_num} 탐색 시작 (오프셋: {offset}) ---")
        
        obj_data = self.raw_pdf[offset:]
        endobj_pos = obj_data.find(b'endobj')
        if endobj_pos == -1:
            print(f"오류: 객체 {obj_num} {gen_num}의 'endobj'를 찾을 수 없습니다.")
            return None
        
        obj_keyword_pos = obj_data.find(b'obj')
        # obj 키워드와 개행문자를 제외한 순수 바디
        obj_body = obj_data[obj_keyword_pos+3:endobj_pos].strip()

        # 스트림 처리 및 내용 출력
        content_to_print, is_stream = self._decode_stream(obj_body)
        
        if is_stream:
            print(f"  [스트림 객체 내용 (압축 해제 시도됨)]")
        else:
            print(f"  [일반 객체 내용]")

        # 읽기 좋게 디코딩하여 출력
        try:
            print(content_to_print.decode('utf-8', errors='replace'))
        except (UnicodeDecodeError, AttributeError):
            print(content_to_print)
            
        print(f"--- 객체 {obj_num} {gen_num} 탐색 종료 ---")
        
        # 상세 내용을 출력한 후, 메소드 체이닝을 위해 PdfObject 인스턴스를 반환
        return PdfObject(obj_num, gen_num, obj_body, self)

    def _decode_stream(self, obj_body):
        parts = obj_body.split(b'stream', 1)
        if len(parts) < 2: return obj_body, False
        dictionary_raw, stream_raw = parts
        stream_raw = stream_raw.strip().removesuffix(b'endstream').strip()
        if b'/FlateDecode' in dictionary_raw:
            try: return zlib.decompress(stream_raw), True
            except zlib.error: return stream_raw, True # 오류 시 원본 반환
        return stream_raw, True

    def _parse_tounicode_map(self, tounicode_obj_num: int) -> dict:
        """ToUnicode CMap을 파싱하여 {코드:문자} 딕셔너리를 생성합니다."""
        if tounicode_obj_num in self._tounicode_map_cache:
            return self._tounicode_map_cache[tounicode_obj_num]
        
        cmap_object = self.find_obj(tounicode_obj_num, 0)
        if not cmap_object: return {}
        
        decompressed_cmap, _ = self._decode_stream(cmap_object.body)
        cmap_data = decompressed_cmap.decode('utf-8', 'ignore')

        mapping = {}
        bfchar = re.findall(r"beginbfchar(.*?)endbfchar", cmap_data, re.DOTALL)
        bfrange = re.findall(r"beginbfrange(.*?)endbfrange", cmap_data, re.DOTALL)

        for block in bfchar:
            for m in re.finditer(r"<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>", block):
                mapping[int(m.group(1), 16)] = chr(int(m.group(2), 16))
        
        for block in bfrange:
            for m in re.finditer(r"<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>", block):
                s_code, e_code, s_uni = [int(g, 16) for g in m.groups()]
                for i in range(e_code - s_code + 1):
                    mapping[s_code + i] = chr(s_uni + i)

        self._tounicode_map_cache[tounicode_obj_num] = mapping
        return mapping