# s307_pdf.py
import re
import zlib
import tkinter as tk
from tkinter import font as tkFont

class RenderableText:
    """
    해독된 텍스트와 각 글자의 좌표 정보를 담고, GUI 시각화 기능을 제공하는 클래스입니다.
    """
    def __init__(self, render_list, page_height=842):
        self.render_list = render_list # [(char, x, y, font_size), ...] 형태의 리스트
        self.page_height = page_height # PDF 페이지 높이 (좌표 변환용)

    def __repr__(self):
        # 객체를 print하면 해독된 전체 텍스트를 보여줍니다.
        return "".join([item[0] for item in self.render_list])

    def _update_canvas(self, index=0):
        # Canvas에 텍스트를 그리는 내부 함수
        if index < len(self.render_list):
            char, x, y, font_size = self.render_list[index]
            
            # 이미 decode에서 Y 좌표를 조정했으므로 추가 변환 불필요
            # 단, 화면 경계를 벗어나지 않도록 조정
            page_width = 595  # PDF 페이지 너비
            canvas_x = max(10, min(x, page_width - 10))  # 좌우 경계 체크
            canvas_y = max(20, min(y, self.page_height - 20))  # 상하 경계 체크
            
            # 디버깅을 위해 처음 몇 글자의 좌표 출력
            if index < 10:
                print(f"글자 {index}: '{char}' at ({canvas_x}, {canvas_y}), 폰트크기: {font_size}")
            
            # Canvas에 텍스트 아이템 생성. 폰트 크기도 동적으로 적용
            current_font = tkFont.Font(family="Malgun Gothic", size=int(font_size))
            self.canvas.create_text(canvas_x, canvas_y, text=char, font=current_font, anchor="sw", fill="black")
            
            # 1초에 한 글자씩 표시 (1000ms = 1초)
            self.root.after(100, lambda: self._update_canvas(index + 1))
        else:
            print("GUI 렌더링 완료.")

    def gui(self):
        """
        tkinter Canvas를 사용하여 해독된 텍스트를 좌표에 맞게 한 글자씩 그립니다.
        """
        print(f"\n좌표 기반 GUI 리더를 시작합니다... (총 {len(self.render_list)}글자)")
        self.root = tk.Tk()
        self.root.title("s307_pdf 좌표 기반 리더")
        
        page_width = 595
        self.root.geometry(f"{int(page_width)+20}x{int(self.page_height)+20}")

        self.canvas = tk.Canvas(self.root, width=page_width, height=self.page_height, bg="white")
        self.canvas.pack(padx=10, pady=10)
        
        self._update_canvas()
        self.root.mainloop()

class PdfObject:
    def __init__(self, obj_num, gen_num, body_bytes, parser_instance):
        self.obj_num, self.gen_num, self.body, self._parser = obj_num, gen_num, body_bytes, parser_instance

    def __repr__(self): return repr(self.body)

    def decode(self, tounicode_obj_num: int):
        """
        [수정됨] ISO 32000 표준에 따라 콘텐츠 스트림을 순차적으로 파싱하여
        정확한 좌표에 텍스트를 배치하고, RenderableText 객체를 반환합니다.
        """
        print(f"\n--- 객체 {self.obj_num} 텍스트 및 좌표 해석 시작 (해독표: 객체 {tounicode_obj_num}) ---")
        tounicode_map = self._parser._parse_tounicode_map(tounicode_obj_num)
        if not tounicode_map:
            print("경고: ToUnicode 맵을 찾을 수 없습니다.")
            return None

        stream, is_stream = self._parser._decode_stream(self.body)
        if not is_stream:
            print("경고: 스트림이 아닙니다.")
            return None

        render_list = []
        
        # --- 그래픽 상태 변수 ---
        # 텍스트 매트릭스 (Tm): 글자의 위치, 크기, 방향을 결정합니다.
        # ISO 32000-1:2008, 9.4.1절에 따라 BT(Begin Text) 시 단위 행렬로 초기화됩니다.
        tm = [1, 0, 0, 1, 0, 0] 
        
        # 텍스트 라인 매트릭스 (Tlm): 현재 라인의 시작점을 기억합니다.
        # ISO 32000-1:2008, 9.4.2절 참조.
        tlm = [1, 0, 0, 1, 0, 0]

        font_size = 12  # 기본 폰트 크기
        char_spacing = 0 # 글자 간격 (Tc)
        word_spacing = 0 # 단어 간격 (Tw)
        
        # --- 콘텐츠 스트림 순차 파싱 ---
        # ISO 32000-1:2008, 7.8.2절에 따라 콘텐츠 스트림은 연산자와 피연산자의 연속입니다.
        # 연산자는 피연산자 뒤에 옵니다 (후위 표기법).
        content = stream.decode('latin-1') # 바이트를 일단 문자열로 변환
        
        # 정규표현식을 사용하여 피연산자와 연산자를 분리합니다.
        # 예: '100 200 Td', '(Hello) Tj', '/F1 12 Tf'
        tokens = re.findall(r"([^\s()<>\[\]/]+|[\(\[<].*?[\)\]>])", content)
        
        operands = []
        for token in tokens:
            if token == 'BT':
                # ISO 32000-1:2008, Table 107: BT는 Tm과 Tlm을 단위 행렬로 초기화합니다.
                tm = [1, 0, 0, 1, 0, 0]
                tlm = [1, 0, 0, 1, 0, 0]
                operands.clear()
            elif token == 'ET':
                operands.clear()
            elif token == 'Tf':
                # ISO 32000-1:2008, Table 105: 폰트와 크기를 설정합니다.
                if len(operands) >= 2:
                    try:
                        font_size = float(operands[-1])
                    except ValueError:
                        pass # 폰트 이름만 있는 경우 무시
                operands.clear()
            elif token == 'Td':
                # ISO 32000-1:2008, Table 108: 다음 라인의 시작점으로 이동합니다.
                if len(operands) >= 2:
                    tx, ty = float(operands[-2]), float(operands[-1])
                    # Tlm = [1 0 0 1 tx ty] * Tlm
                    new_tlm = [tlm[0], tlm[1], tlm[2], tlm[3], tlm[0]*tx + tlm[2]*ty + tlm[4], tlm[1]*tx + tlm[3]*ty + tlm[5]]
                    tm = new_tlm
                    tlm = new_tlm
                operands.clear()
            elif token == 'Tm':
                # ISO 32000-1:2008, Table 108: 텍스트 매트릭스와 라인 매트릭스를 설정합니다.
                if len(operands) >= 6:
                    tm = [float(op) for op in operands[-6:]]
                    tlm = tm[:]
                operands.clear()
            elif token == 'T*':
                # ISO 32000-1:2008, Table 108: 다음 라인으로 이동. 0 -Tl Td 와 동일.
                # 여기서는 Tl(leading)을 1.2 * font_size 로 근사합니다.
                leading = 1.2 * font_size
                tx, ty = 0, -leading
                new_tlm = [tlm[0], tlm[1], tlm[2], tlm[3], tlm[0]*tx + tlm[2]*ty + tlm[4], tlm[1]*tx + tlm[3]*ty + tlm[5]]
                tm = new_tlm
                tlm = new_tlm
                operands.clear()
            elif token == 'Tj':
                # ISO 32000-1:2008, Table 109: 텍스트 문자열을 출력합니다.
                if operands:
                    text_str = operands.pop()
                    if text_str.startswith('(') and text_str.endswith(')'):
                        byte_str = text_str[1:-1].encode('latin-1')
                        # 2바이트씩 처리
                        for i in range(0, len(byte_str), 2):
                            if i + 1 < len(byte_str):
                                char_code = int.from_bytes(byte_str[i:i+2], "big")
                                char = tounicode_map.get(char_code, '?')
                                
                                x, y = tm[4], tm[5] # 현재 좌표
                                render_list.append((char, x, y, font_size))
                                
                                # 다음 글자 위치로 Tm 업데이트 (근사치, 실제로는 폰트 너비 필요)
                                char_width = font_size * 0.6 
                                tm[4] += char_width
                operands.clear()
            elif token == 'TJ':
                # ISO 32000-1:2008, Table 109: 개별 글자 위치를 조정한 텍스트를 출력합니다.
                if operands:
                    array_str = operands.pop()
                    items = re.findall(r"\((.*?)\)|(-?\d+)", array_str)
                    for item in items:
                        if item[0]: # 문자열 부분
                            byte_str = item[0].encode('latin-1')
                            for i in range(0, len(byte_str), 2):
                                if i + 1 < len(byte_str):
                                    char_code = int.from_bytes(byte_str[i:i+2], "big")
                                    char = tounicode_map.get(char_code, '?')
                                    x, y = tm[4], tm[5]
                                    render_list.append((char, x, y, font_size))
                                    char_width = font_size * 0.6 
                                    tm[4] += char_width
                        elif item[1]: # 숫자 (위치 조정) 부분
                            adjust = float(item[1])
                            # 1000분의 1 단위 텍스트 공간이므로 font_size에 비례하여 조정
                            tm[4] -= (adjust / 1000) * font_size
                operands.clear()
            else:
                # 연산자가 아니면 피연산자로 간주
                operands.append(token)
                
        # PDF의 Y좌표는 아래가 0이므로, GUI를 위해 위가 0이 되도록 변환합니다.
        # 페이지 높이는 MediaBox에서 가져오는 것이 가장 정확합니다. 여기서는 842(A4)로 가정합니다.
        page_height = 842 
        adjusted_render_list = [(char, x, page_height - y, size) for char, x, y, size in render_list]

        print(f"좌표 및 텍스트 해석 완료. 총 {len(adjusted_render_list)}개의 글자를 추출했습니다.")
        print(f"추출된 텍스트 미리보기: {''.join([item[0] for item in adjusted_render_list[:50]])}...")
        return RenderableText(adjusted_render_list, page_height)

class s307_pdf:
    # __init__, help, get_xref, find_obj, _decode_stream, _parse_tounicode_map 등은 제공된 코드와 거의 동일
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
  - 실행: get_header(), get_xref(), get_trailer(), find_obj(...)

[6단계] 텍스트 스트림 좌표 해석
  - 설명: find_obj()로 스트림 객체를 찾고 .decode()를 연결하여
          좌표와 텍스트 정보가 담긴 RenderableText 객체를 얻습니다.
  - 실행: renderable_obj = pdf_parser.find_obj(5, 0).decode(13)

[7단계] 좌표 기반 GUI 리더 실행 (최종 단계)
  - 설명: 6단계에서 얻은 객체에 .gui()를 연결하여 PDF가 그려지는
          과정을 시뮬레이션합니다.
  - 실행: pdf_parser.find_obj(5, 0).decode(13).gui()
======================================================================
        """)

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
        lines, obj_num = xref_raw.strip().splitlines(), 0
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
        end_pos, start_pos = obj_data.find(b'endobj'), obj_data.find(b'obj')
        if end_pos == -1 or start_pos == -1: return None
        body = obj_data[start_pos+3:end_pos].strip()
        if verbose:
            print(f"\n--- 객체 {obj_num} {gen_num} (오프셋: {offset}) ---")
            print(repr(body))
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
        if tounicode_obj_num in self._tounicode_map_cache: return self._tounicode_map_cache[tounicode_obj_num]
        cmap_obj = self.find_obj(tounicode_obj_num, 0)
        if not cmap_obj: return {}
        cmap_stream, _ = self._decode_stream(cmap_obj.body)
        cmap_data = cmap_stream.decode('utf-8', 'ignore')
        mapping = {}
        bfchar = re.findall(r"beginbfchar(.*?)endbfchar", cmap_data, re.DOTALL)
        bfrange = re.findall(r"beginbfrange(.*?)endbfrange", cmap_data, re.DOTALL)
        for block in bfchar:
            for m in re.finditer(r"<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>", block): mapping[int(m.group(1), 16)] = chr(int(m.group(2), 16))
        for block in bfrange:
            for m in re.finditer(r"<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>", block):
                s_code, e_code, s_uni = [int(g, 16) for g in m.groups()]
                for i in range(e_code - s_code + 1): mapping[s_code + i] = chr(s_uni + i)
        self._tounicode_map_cache[tounicode_obj_num] = mapping
        return mapping

