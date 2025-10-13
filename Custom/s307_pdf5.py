# s307_pdf.py 가장 성공한 코드
import re
import zlib
import tkinter as tk # GUI를 위한 tkinter 라이브러리 임포트
from tkinter import font as tkFont

class DecodedText:
    """
    해독된 텍스트를 담고, GUI 시각화 기능을 제공하는 헬퍼 클래스입니다.
    """
    def __init__(self, text):
        self.text = text

    def __repr__(self):
        # 객체를 print하면 해독된 전체 텍스트를 보여줍니다.
        return self.text

    def _update_text(self, index=0):
        # 1초에 한 글자씩 Label의 텍스트를 업데이트하는 내부 함수
        if index < len(self.text):
            # 다음 글자까지 포함하여 텍스트를 업데이트
            self.label.config(text=self.text[:index + 1])
            # 1000ms(1초) 후에 다음 글자를 위해 스스로를 다시 호출
            self.root.after(1000, lambda: self._update_text(index + 1))
        else:
            print("텍스트 출력 완료.")

    def gui(self):
        """
        tkinter를 사용하여 해독된 텍스트를 한 글자씩 보여주는 GUI 창을 엽니다.
        """
        print("\nGUI 리더를 시작합니다...")
        self.root = tk.Tk()
        self.root.title("s307_pdf 리더")
        self.root.geometry("800x600")

        # 텍스트를 표시할 Label 위젯 생성
        default_font = tkFont.nametofont("TkDefaultFont")
        default_font.configure(size=14)
        self.label = tk.Label(self.root, text="", wraplength=780, justify="left", font=default_font, anchor="nw")
        self.label.pack(expand=True, fill="both", padx=10, pady=10)

        # 텍스트 업데이트 시작
        self._update_text()

        # GUI 이벤트 루프 시작
        self.root.mainloop()


class PdfObject:
    """
    PDF의 간접 객체를 나타내는 헬퍼 클래스입니다.
    """
    def __init__(self, obj_num, gen_num, body_bytes, parser_instance):
        self.obj_num = obj_num
        self.gen_num = gen_num
        self.body = body_bytes
        self._parser = parser_instance

    def __repr__(self):
        return repr(self.body)

    def decode(self, tounicode_obj_num: int):
        """
        [변경] 스트림을 해독하여 텍스트를 반환하는 대신,
        해독된 텍스트를 담은 DecodedText 객체를 반환합니다.
        """
        print(f"\n--- 객체 {self.obj_num} {self.gen_num}의 텍스트 해독 시작 (해독표: 객체 {tounicode_obj_num}) ---")
        tounicode_map = self._parser._parse_tounicode_map(tounicode_obj_num)
        if not tounicode_map:
            print("오류: ToUnicode 맵 파싱 실패")
            return None
        
        decompressed_stream, is_stream = self._parser._decode_stream(self.body)
        if not is_stream:
            print("오류: 스트림 객체가 아닙니다.")
            return None

        full_text = ""
        text_ops = re.findall(b"(\\[.*?\\])TJ|\\((.*?)\\)Tj", decompressed_stream)
        for op_group in text_ops:
            tj_array, tj_string = op_group
            current_bytes = b''
            if tj_array:
                hex_codes = re.findall(b"<([0-9a-fA-F]+)>", tj_array)
                for code in hex_codes:
                    current_bytes += bytes.fromhex(code.decode('ascii'))
            elif tj_string:
                current_bytes = tj_string
            
            for i in range(0, len(current_bytes), 2):
                if i + 1 < len(current_bytes):
                    char_code = int.from_bytes(current_bytes[i:i+2], "big")
                    full_text += tounicode_map.get(char_code, '?')

        print("텍스트 해독 완료. DecodedText 객체를 반환합니다.")
        return DecodedText(full_text)


class s307_pdf:
    """
    ISO 32000 표준에 기반하여 PDF의 구조를 단계별로 탐색하고 학습할 수 있도록 설계된
    대화형 PDF 파서입니다.
    """
    def __init__(self, pdf_path):
        try:
            with open(pdf_path, "rb") as file: self.raw_pdf = file.read()
        except FileNotFoundError: self.raw_pdf = None
        self.header, self.startxref_offset, self.xref, self.trailer = None, None, {}, None
        self._tounicode_map_cache = {}

    def help(self):
        print("""
======================================================================
                  s307_pdf 라이브러리 최종 사용법
======================================================================
[1~5단계] 구조 분석 및 객체 탐색
  - 실행: get_header(), get_startxref(), get_xref(), get_trailer(), find_obj(...)

[6단계] 텍스트 스트림 해독
  - 설명: find_obj()로 스트림 객체를 찾고 .decode()를 연결하여
          DecodedText 객체를 얻습니다.
  - 실행: decoded_obj = pdf_parser.find_obj(5, 0).decode(13)
  - 확인: print(decoded_obj)

[7단계] GUI로 텍스트 시각화 (최종 단계)
  - 설명: 6단계에서 얻은 DecodedText 객체에 .gui()를 연결하여
          한 글자씩 텍스트가 써지는 GUI 리더를 실행합니다.
  - 실행: pdf_parser.find_obj(5, 0).decode(13).gui()
======================================================================
        """)

    # --- 기본 파싱 함수들 ---
    def get_header(self):
        if not self.raw_pdf: return None
        m = re.search(b'%PDF-\\d\\.\\d', self.raw_pdf[:1024]); self.header = m.group(0).decode('ascii') if m else None
        return self.header

    def get_startxref(self):
        if not self.raw_pdf: return None
        pos = self.raw_pdf.rfind(b'startxref'); 
        if pos == -1: return None
        s = self.raw_pdf[pos + 9:].split(b'%%EOF')[0]; self.startxref_offset = int(s.strip())
        return self.startxref_offset

    def get_xref(self):
        if self.startxref_offset is None: self.get_startxref()
        if self.startxref_offset is None: return None
        xref_raw = self.raw_pdf[self.startxref_offset:].split(b'trailer')[0]
        lines = xref_raw.strip().splitlines(); obj_num = 0
        for line in lines[1:]:
            line = line.strip()
            if not line: continue
            parts = line.split()
            if len(parts) == 2 and all(p.isdigit() for p in parts): obj_num = int(parts[0])
            elif len(line) > 17:
                offset, gen, stat = int(line[:10]), int(line[11:16]), line[17:18].decode('ascii', 'ignore')
                if stat == 'n': self.xref[(obj_num, gen)] = offset
                obj_num += 1
        return self.xref
    
    def get_trailer(self):
        if self.startxref_offset is None: self.get_startxref()
        if self.startxref_offset is None: return None
        trailer_raw = self.raw_pdf[self.startxref_offset:]
        trailer_start = trailer_raw.find(b'trailer')
        if trailer_start == -1: return None
        m = re.search(b'<<(.*?)>>', trailer_raw[trailer_start:], re.DOTALL)
        self.trailer = m.group(1).strip() if m else None
        return self.trailer
        
    def find_obj(self, obj_num, gen_num=0, verbose=False):
        if not self.xref: self.get_xref()
        if not self.xref or (obj_num, gen_num) not in self.xref: return None
        offset = self.xref[(obj_num, gen_num)]
        obj_data = self.raw_pdf[offset:]
        end_pos = obj_data.find(b'endobj')
        if end_pos == -1: return None
        start_pos = obj_data.find(b'obj')
        body = obj_data[start_pos+3:end_pos].strip()
        if verbose:
            print(f"\n--- 객체 {obj_num} {gen_num} (오프셋: {offset}) ---")
            print(repr(body))
            print("-" * (25 + len(str(obj_num)) + len(str(gen_num))))
        return PdfObject(obj_num, gen_num, body, self)

    def _decode_stream(self, obj_body):
        parts = obj_body.split(b'stream', 1)
        if len(parts) < 2: return obj_body, False
        dict_raw, stream_raw = parts
        stream_raw = stream_raw.strip().removesuffix(b'endstream').strip()
        if b'/FlateDecode' in dict_raw:
            try: return zlib.decompress(stream_raw), True
            except zlib.error: return stream_raw, True
        return stream_raw, True

    def _parse_tounicode_map(self, tounicode_obj_num: int) -> dict:
        if tounicode_obj_num in self._tounicode_map_cache:
            return self._tounicode_map_cache[tounicode_obj_num]
        cmap_obj = self.find_obj(tounicode_obj_num, 0)
        if not cmap_obj: return {}
        cmap_stream, _ = self._decode_stream(cmap_obj.body)
        cmap_data = cmap_stream.decode('utf-8', 'ignore')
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