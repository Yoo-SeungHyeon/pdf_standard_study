# s307_pdf.py
import re
import zlib

class s307_pdf:
    """
    ISO 32000 표준에 기반하여 PDF의 구조를 단계별로 탐색하고,
    암호화된 텍스트 스트림을 해독하는 기능을 포함한 대화형 PDF 파서입니다.
    """
    def __init__(self, pdf_path):
        print(f"'{pdf_path}' 파일을 로드합니다.")
        try:
            with open(pdf_path, "rb") as file:
                self.raw_pdf = file.read()
            print("파일 로드 완료.")
        except FileNotFoundError:
            print(f"오류: '{pdf_path}' 파일을 찾을 수 없습니다.")
            self.raw_pdf = None
        
        self.header = None
        self.startxref_offset = None
        self.xref = {}
        self.trailer = None
        self._tounicode_map_cache = {}

    def help(self):
        """PDF를 해독하는 순서와 그에 맞는 함수를 안내합니다."""
        print("""
======================================================================
           s307_pdf 라이브러리 사용법 (PDF 해독 순서)
======================================================================
[1~5단계] 구조 분석 및 객체 탐색
  - 실행: get_header(), get_startxref(), get_xref(), get_trailer(), find_obj(...)

[6단계] 암호화된 텍스트 스트림 해독 (최종 단계)
  - 설명: 페이지(/Contents)와 폰트(/ToUnicode) 객체의 참조를 확인한 후,
          이 함수로 실제 텍스트를 추출합니다.
  - 실행: pdf_parser.decode_text_from_stream(
              contents_obj_num=5,  # 예: 페이지의 /Contents 객체 번호
              tounicode_obj_num=13 # 예: 폰트의 /ToUnicode 객체 번호
          )
======================================================================
        """)

    # --- 이전 단계 함수들은 변경 없음 ---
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
                offset, gen_num, status = int(line[:10]), int(line[11:16]), line[17:18].decode('ascii', 'ignore')
                if status == 'n': self.xref[(current_obj_num, gen_num)] = offset
                current_obj_num += 1
        return self.xref

    def get_trailer(self):
        if self.startxref_offset is None: return None
        trailer_search_area = self.raw_pdf[self.startxref_offset:]
        trailer_start = trailer_search_area.find(b'trailer')
        if trailer_start == -1: return None
        trailer_raw = trailer_search_area[trailer_start:]
        dict_match = re.search(b'<<(.*?)>>', trailer_raw, re.DOTALL)
        if not dict_match: return None
        self.trailer = dict_match.group(1).strip()
        return self.trailer
        
    def find_obj(self, obj_num, gen_num=0, verbose=False):
        if not self.xref: return None
        if (obj_num, gen_num) not in self.xref: return None
        offset = self.xref[(obj_num, gen_num)]
        obj_data = self.raw_pdf[offset:]
        endobj_pos = obj_data.find(b'endobj')
        if endobj_pos == -1: return None
        obj_block = obj_data[:endobj_pos]
        obj_keyword_pos = obj_block.find(b'obj')
        obj_body = obj_block[obj_keyword_pos+3:].strip()
        
        if verbose: # 상세 출력이 필요할 때만 출력
            print(f"\n--- 객체 {obj_num} {gen_num} 탐색 시작 (오프셋: {offset}) ---")
            content_to_print, is_stream = self._decode_stream(obj_body)
            print(f"  [{'스트림' if is_stream else '일반'} 객체 내용 ({'압축 해제됨' if is_stream else ''})]")
            try:
                print(content_to_print.decode('utf-8', 'replace'))
            except (UnicodeDecodeError, AttributeError):
                print(content_to_print)
            print(f"--- 객체 {obj_num} {gen_num} 탐색 종료 ---")
        return obj_body

    def _decode_stream(self, obj_body):
        parts = obj_body.split(b'stream', 1)
        if len(parts) < 2: return obj_body, False
        dictionary_raw, stream_raw = parts
        stream_raw = stream_raw.strip().removesuffix(b'endstream').strip()
        if b'/FlateDecode' in dictionary_raw:
            try: return zlib.decompress(stream_raw), True
            except zlib.error: return stream_raw, True
        return stream_raw, True

    def _parse_tounicode_map(self, tounicode_obj_num: int) -> dict:
        if tounicode_obj_num in self._tounicode_map_cache:
            return self._tounicode_map_cache[tounicode_obj_num]

        print(f"\nToUnicode 해독표 (객체 {tounicode_obj_num}) 파싱 중...")
        cmap_obj_body = self.find_obj(tounicode_obj_num, 0)
        if not cmap_obj_body: return {}
        
        decompressed_cmap, _ = self._decode_stream(cmap_obj_body)
        cmap_data = decompressed_cmap.decode('utf-8', 'ignore')

        mapping = {}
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
        """[버그 수정] ToUnicode 맵을 사용하여 텍스트 콘텐츠 스트림을 해독하고 출력합니다."""
        tounicode_map = self._parse_tounicode_map(tounicode_obj_num)
        if not tounicode_map:
            print("오류: ToUnicode 맵을 파싱할 수 없습니다.")
            return

        print(f"\n콘텐츠 스트림 (객체 {contents_obj_num}) 해독 시작...")
        contents_obj_body = self.find_obj(contents_obj_num, 0)
        if not contents_obj_body: return
        
        stream_data, _ = self._decode_stream(contents_obj_body)
        if not stream_data: return

        full_text = ""
        # Tj (괄호) 또는 TJ (대괄호) 명령어를 찾습니다.
        text_ops = re.findall(b"(\\[.*?\\])TJ|\\((.*?)\\)Tj", stream_data)

        for op_group in text_ops:
            tj_array_content = op_group[0]  # [...]TJ 에서 [...] 부분을 캡처
            tj_string_content = op_group[1] # (...)Tj 에서 ... 부분을 캡처

            current_bytes = b''
            if tj_array_content: # TJ 명령어의 경우
                hex_codes = re.findall(b"<([0-9a-fA-F]+)>", tj_array_content)
                for code in hex_codes:
                    current_bytes += bytes.fromhex(code.decode('ascii'))
            elif tj_string_content: # Tj 명령어의 경우
                current_bytes = tj_string_content

            # 수집된 바이트를 2바이트씩 묶어 문자로 변환합니다.
            for i in range(0, len(current_bytes), 2):
                if i + 1 < len(current_bytes):
                    char_code = int.from_bytes(current_bytes[i:i+2], "big")
                    full_text += tounicode_map.get(char_code, '<?>') # 맵에 없으면 <?> 출력

        print("\n--- [해독된 텍스트 결과] ---")
        print(full_text)
        print("--------------------------")