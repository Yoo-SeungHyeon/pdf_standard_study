# s307_pdf.py
import re
import zlib

class s307_pdf:
    """
    ISO 32000 표준에 기반하여 PDF의 구조를 단계별로 탐색하고 학습할 수 있도록 설계된
    대화형 PDF 파서입니다. help() 메소드를 통해 사용법을 확인할 수 있습니다.
    """
    def __init__(self, pdf_path):
        """
        PDF 파일을 바이너리 모드로 읽어들입니다.
        - pdf_path (str): 분석할 PDF 파일의 경로
        """
        print(f"'{pdf_path}' 파일을 로드합니다.")
        try:
            with open(pdf_path, "rb") as file:
                self.raw_pdf = file.read()
            print("파일 로드 완료.")
        except FileNotFoundError:
            print(f"오류: '{pdf_path}' 파일을 찾을 수 없습니다.")
            self.raw_pdf = None
        
        # 각 단계의 결과를 저장할 속성들을 초기화합니다.
        self.header = None
        self.startxref_offset = None
        self.xref = {}
        self.trailer = None
        # Body는 특정 객체들의 집합이므로, find_obj()를 통해 탐색합니다.
        self._tounicode_map_cache = {}

    def help(self):
        """PDF를 해독하는 순서와 그에 맞는 함수를 안내합니다."""
        print("""
======================================================================
           s307_pdf 라이브러리 사용법 (PDF 해독 순서)
======================================================================
PDF 파일은 정해진 구조를 가지고 있으며, 보통 파일의 끝에서부터 역순으로
중요 정보를 찾아 나갑니다. 아래 순서대로 함수를 실행하며 PDF를 탐험해 보세요.

[1단계] 헤더 확인 (PDF 버전 정보)
  - 실행: pdf_parser.get_header()
  - 확인: pdf_parser.header

[2단계] startxref 오프셋 찾기 (모든 탐색의 시작점)
  - 설명: 파일의 맨 끝에서 'startxref' 값을 찾아 상호 참조 테이블(xref)의
          시작 위치를 알아냅니다. (ISO 32000-1, 7.5.5)
  - 실행: pdf_parser.get_startxref()
  - 확인: pdf_parser.startxref_offset

[3단계] 상호 참조 테이블(xref) 파싱
  - 설명: 2단계에서 찾은 오프셋으로 이동하여 파일 내 모든 객체들의 주소록인
          xref 테이블을 읽어옵니다. (ISO 32000-1, 7.5.4)
  - 실행: pdf_parser.get_xref()
  - 확인: pdf_parser.xref

[4단계] 트레일러(trailer) 딕셔너리 파싱
  - 설명: xref 테이블 바로 뒤에 있으며, 문서의 루트(Root) 객체 등 핵심 정보가
          담긴 트레일러를 읽습니다. (ISO 32000-1, 7.5.5)
  - 실행: pdf_parser.get_trailer()
  - 확인: pdf_parser.trailer

[5단계] 본문(Body)의 객체(Object) 직접 탐색
  - 설명: 3, 4단계에서 얻은 정보를 바탕으로 원하는 객체를 직접 찾아볼 수
          있습니다. 예를 들어, 트레일러에서 찾은 Root 객체를 탐색해 보세요.
          (ISO 32000-1, 7.3.10)
  - 실행: pdf_parser.find_obj(객체번호, 생성번호)
          (예: trailer에서 '/Root 12 0 R'을 확인했다면 find_obj(12, 0) 실행)
[6단계] 암호화된 텍스트 스트림 해독 (최종 단계)
  - 설명: 페이지(/Contents)와 폰트(/ToUnicode) 객체의 참조를 확인한 후,
          이 함수로 실제 텍스트를 추출합니다.
  - 실행: pdf_parser.decode_text_from_stream(
              contents_obj_num=5,  # 예: 페이지의 /Contents 객체 번호
              tounicode_obj_num=13 # 예: 폰트의 /ToUnicode 객체 번호
          )
======================================================================
        """)

    def get_header(self):
        """
        1. PDF 헤더를 파싱하여 버전을 확인하고 self.header에 저장합니다.
        ISO 32000-1, 7.5.2 "File header" - 파일의 첫 줄은 '%PDF-x.y' 형태여야 합니다.
        """
        if not self.raw_pdf: return None
        
        header_match = re.search(b'%PDF-\\d\\.\\d', self.raw_pdf[:1024]) # 보통 맨 앞에 있음
        if header_match:
            self.header = header_match.group(0).decode('ascii')
            print(f"헤더 발견: {self.header}")
        else:
            print("오류: PDF 헤더를 찾을 수 없습니다.")
        return self.header

    def get_startxref(self):
        """
        2. 'startxref' 키워드를 찾아 마지막 xref 테이블의 오프셋을 self.startxref_offset에 저장합니다.
        """
        if not self.raw_pdf: return None
        
        print("'startxref' 위치를 찾는 중...")
        startxref_keyword_pos = self.raw_pdf.rfind(b'startxref')
        if startxref_keyword_pos == -1:
            print("오류: 'startxref' 키워드를 찾을 수 없습니다.")
            return None
        
        xref_offset_str = self.raw_pdf[startxref_keyword_pos + len(b'startxref'):].split(b'%%EOF')[0]
        self.startxref_offset = int(xref_offset_str.strip())
        print(f"startxref 오프셋 발견: {self.startxref_offset}")
        return self.startxref_offset

    def get_xref(self):
        """
        3. startxref 오프셋을 이용해 xref 테이블을 파싱하고 self.xref 딕셔너리에 저장합니다.
        """
        if self.startxref_offset is None:
            print("먼저 get_startxref()를 실행하여 xref 오프셋을 찾아야 합니다.")
            return None

        print(f"{self.startxref_offset} 위치에서 상호 참조 테이블(xref)을 파싱합니다.")
        xref_table_raw = self.raw_pdf[self.startxref_offset:].split(b'trailer')[0]
        lines = xref_table_raw.strip().splitlines()
        
        current_obj_num = 0
        is_first_header = True # 'xref' 라인 이후 첫번째 서브섹션 헤더
        
        for line in lines[1:]: # 'xref' 키워드 라인 제외
            line = line.strip()
            if not line: continue

            parts = line.split()
            if len(parts) == 2 and all(p.isdigit() for p in parts):
                current_obj_num = int(parts[0])
            elif len(line) > 17: # xref 엔트리 라인
                offset = int(line[:10])
                gen_num = int(line[11:16])
                status = line[17:18].decode('ascii', errors='ignore')
                
                if status == 'n': # 'in-use' 객체만 저장
                    self.xref[(current_obj_num, gen_num)] = offset
                current_obj_num += 1
        
        print(f"xref 파싱 완료. {len(self.xref)}개의 객체 정보를 로드했습니다.")
        return self.xref

    def get_trailer(self):
        """
        4. 마지막 xref 테이블 이후의 trailer 딕셔너리를 파싱하여 self.trailer에 저장합니다.
        """
        if self.startxref_offset is None:
            print("먼저 get_startxref()를 실행하여 xref 오프셋을 찾아야 합니다.")
            return None
            
        print("트레일러(trailer) 딕셔너리를 파싱합니다.")
        # trailer 키워드는 보통 startxref 값 근처에 있습니다.
        trailer_search_area = self.raw_pdf[self.startxref_offset:]
        trailer_start = trailer_search_area.find(b'trailer')
        
        if trailer_start == -1:
            print("오류: trailer 키워드를 찾을 수 없습니다.")
            return None

        trailer_raw = trailer_search_area[trailer_start:]
        dict_match = re.search(b'<<(.*?)>>', trailer_raw, re.DOTALL)
        
        if not dict_match:
            print("오류: 트레일러 딕셔너리(<<...>>)를 찾을 수 없습니다.")
            return None

        self.trailer = dict_match.group(1).strip()
        print("trailer 파싱 완료.")
        try: # 읽기 좋게 디코딩하여 출력
            print("--- Trailer 내용 ---")
            print(self.trailer.decode('utf-8', errors='replace'))
            print("--------------------")
        except:
            pass # 디코딩 실패 시 그냥 넘어감
        return self.trailer

    def find_obj(self, obj_num, gen_num=0):
        """
        5. xref 정보를 바탕으로 특정 객체를 찾아 그 내용을 반환하고 출력합니다.
           스트림 객체인 경우, 압축 해제(/FlateDecode)를 시도합니다.
        """
        if not self.xref:
            print("먼저 get_xref()를 실행하여 객체 주소록을 로드해야 합니다.")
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
        
        obj_block = obj_data[:endobj_pos]
        obj_keyword_pos = obj_block.find(b'obj')
        obj_body = obj_block[obj_keyword_pos+3:].strip()

        # 스트림 처리
        content_to_print, is_stream = self._decode_stream(obj_body)
        
        if is_stream:
            print(f"  [스트림 객체 내용 (압축 해제 시도됨)]")
        else:
            print(f"  [일반 객체 내용]")

        try:
            print(content_to_print.decode('utf-8', errors='replace'))
        except (UnicodeDecodeError, AttributeError):
            print(content_to_print)
            
        print(f"--- 객체 {obj_num} {gen_num} 탐색 종료 ---")
        return obj_body

    def _decode_stream(self, obj_body):
        parts = obj_body.split(b'stream', 1)
        if len(parts) < 2:
            return obj_body, False
        dictionary_raw, stream_raw = parts
        stream_raw = stream_raw.strip()
        if stream_raw.endswith(b'endstream'):
            stream_raw = stream_raw[:-len(b'endstream')].strip()
        if b'/FlateDecode' in dictionary_raw:
            try:
                decompressed_stream = zlib.decompress(stream_raw)
                return decompressed_stream, True
            except zlib.error:
                return stream_raw, True
        return stream_raw, True

    def _parse_tounicode_map(self, tounicode_obj_num: int) -> dict:
        """[신규] ToUnicode CMap을 파싱하여 {코드:문자} 딕셔너리를 생성 (내부 헬퍼)"""
        if tounicode_obj_num in self._tounicode_map_cache:
            return self._tounicode_map_cache[tounicode_obj_num]

        print(f"\nToUnicode 해독표 (객체 {tounicode_obj_num}) 파싱 중...")
        cmap_obj_body = self.find_obj(tounicode_obj_num, 0)
        if not cmap_obj_body: return {}
        
        decompressed_cmap, _ = self._decode_stream(cmap_obj_body)
        cmap_data = decompressed_cmap.decode('utf-8', 'ignore')

        mapping = {}
        # 정규표현식으로 bfchar와 bfrange 블록을 찾습니다.
        bfchar_matches = re.findall(r"beginbfchar(.*?)endbfchar", cmap_data, re.DOTALL)
        bfrange_matches = re.findall(r"beginbfrange(.*?)endbfrange", cmap_data, re.DOTALL)

        for block in bfchar_matches:
            for match in re.finditer(r"<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>", block):
                char_code = int(match.group(1), 16)
                unicode_val = chr(int(match.group(2), 16))
                mapping[char_code] = unicode_val
        
        for block in bfrange_matches:
            for match in re.finditer(r"<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>", block):
                start_code, end_code, start_unicode = [int(g, 16) for g in match.groups()]
                for i in range(end_code - start_code + 1):
                    mapping[start_code + i] = chr(start_unicode + i)

        print(f"해독표 파싱 완료. {len(mapping)}개의 매핑 정보를 로드했습니다.")
        self._tounicode_map_cache[tounicode_obj_num] = mapping
        return mapping

    def decode_text_from_stream(self, contents_obj_num: int, tounicode_obj_num: int):
        """
        [신규 기능] ToUnicode 맵을 사용하여 텍스트 콘텐츠 스트림을 해독하고 출력합니다.
        """
        # 1. 해독표(ToUnicode Map) 가져오기
        tounicode_map = self._parse_tounicode_map(tounicode_obj_num)
        if not tounicode_map:
            print("오류: ToUnicode 맵을 파싱할 수 없습니다.")
            return

        # 2. 암호문(Content Stream) 가져오기
        print(f"\n콘텐츠 스트림 (객체 {contents_obj_num}) 해독 시작...")
        contents_obj_body = self.find_obj(contents_obj_num, 0)
        if not contents_obj_body: return
        
        stream_data, _ = self._decode_stream(contents_obj_body)
        if not stream_data: return

        # 3. 해독표를 이용해 번역하기
        decoded_text = []
        # TJ, Tj 명령어에 포함된 모든 문자열을 찾습니다.
        text_ops = re.findall(b"(\\[.*?\\])TJ|\\((.*?)\\)Tj", stream_data)

        for op_group in text_ops:
            # op_group은 (TJ부분, Tj부분) 형태의 튜플
            op = op_group[0] if op_group[0] else op_group[1]
            
            # 16진수 코드(<...>)와 일반 문자열((...))을 모두 처리
            hex_codes = re.findall(b"<([0-9a-fA-F]+)>", op)
            str_codes = re.findall(b"\\((.*?)\\)", op)
            
            # 16진수 코드 처리
            for code_bytes in hex_codes:
                # 2바이트씩 묶어 문자 코드로 변환
                code_str = code_bytes.decode('ascii')
                for i in range(0, len(code_str), 4): # <0cc9> -> 4글자
                    char_code = int(code_str[i:i+4], 16)
                    decoded_text.append(tounicode_map.get(char_code, '?'))

            # 일반 문자열 처리 (16진수 코드가 아닐 경우)
            if not hex_codes and str_codes:
                # 이 예제에서는 2바이트 인코딩으로 가정
                 for s in str_codes:
                    for i in range(0, len(s), 2):
                        if i + 1 < len(s):
                            char_code = int.from_bytes(s[i:i+2], "big")
                            decoded_text.append(tounicode_map.get(char_code, '?'))
        
        # 줄바꿈 등을 고려하여 보기 좋게 출력
        full_text = "".join(decoded_text).replace('\r', '\n')
        print("\n--- [해독된 텍스트 결과] ---")
        print(full_text)
        print("--------------------------")