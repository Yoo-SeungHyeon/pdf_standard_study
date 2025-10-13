# s307_pdf.py
import re

class s307_pdf:
    """
    A simple PDF parser based on ISO 32000 standard to understand PDF structure.
    """
    def __init__(self, pdf_path):
        """
        1. Reads the raw PDF file.
        ISO 32000-1:2008, 7.5.1 "File structure" specifies that a PDF is a stream of bytes.
        We read it in binary mode 'rb' to preserve the exact byte representation.
        """
        print(f"'{pdf_path}' 파일을 읽습니다.")
        with open(pdf_path, "rb") as file:
            self.raw_pdf = file.read()
        
        self.xref = {} # 객체 번호와 오프셋을 저장할 딕셔너리
        
        # 전체 파싱 과정을 실행
        self.parse()

    def find_startxref(self):
        """
        2. Finds the 'startxref' keyword and returns the offset of the last cross-reference table.
        ISO 32000-1:2008, 7.5.5 "File trailer" states: "The last line of the file shall contain only the end-of-file marker, %%EOF.
        The two preceding lines shall contain the keyword startxref and the byte offset of the cross-reference section."
        """
        print("'startxref' 위치를 찾는 중...")
        startxref_keyword_pos = self.raw_pdf.rfind(b'startxref')
        if startxref_keyword_pos == -1:
            print("오류: 'startxref' 키워드를 찾을 수 없습니다.")
            return None
            
        # startxref 키워드 바로 다음부터 %%EOF 사이의 숫자를 찾습니다.
        xref_offset_str = self.raw_pdf[startxref_keyword_pos + len(b'startxref'):].split(b'%%EOF')[0]
        xref_offset = int(xref_offset_str.strip())
        print(f"찾은 xref 오프셋: {xref_offset}")
        return xref_offset

    def get_xref(self, xref_offset):
        """
        3. Parses the cross-reference table starting from the given offset.
        ISO 32000-1:2008, 7.5.4 "Cross-reference table" describes its structure.
        It starts with 'xref' followed by subsections. Each entry is 20 bytes long.
        Format: 'nnnnnnnnnn ggggg n ' (offset, generation number, in-use/free flag)
        """
        print(f"{xref_offset} 위치에서 상호 참조 테이블(xref)을 파싱합니다.")
        # xref 테이블은 trailer 바로 앞에 위치합니다.
        xref_table_raw = self.raw_pdf[xref_offset:].split(b'trailer')[0]
        lines = xref_table_raw.strip().splitlines() # 라인 단위로 분리

        # 첫 'xref' 라인은 건너뜁니다.
        current_obj_num = 0
        for line in lines[1:]:
            line = line.strip()
            if b' ' in line: # 객체 번호와 개수를 나타내는 서브섹션 헤더
                parts = line.split()
                if len(parts) == 2:
                    current_obj_num = int(parts[0])
                    # num_entries = int(parts[1]) # 이 예제에서는 사용하지 않음
            else: # 실제 xref 엔트리 (20바이트)
                offset = int(line[:10])
                gen_num = int(line[11:16])
                status = line[17:18].decode('ascii')
                
                if status == 'n': # 'n' means in-use. 'f' means free.
                    # 객체 번호와 생성 번호를 키로 사용하여 오프셋 저장
                    self.xref[(current_obj_num, gen_num)] = offset
                current_obj_num += 1

    def get_trailer(self, xref_offset):
        """
        4. Parses the trailer dictionary.
        ISO 32000-1:2008, 7.5.5 "File trailer" defines the trailer dictionary, which starts with 'trailer' keyword.
        It contains important keys like /Size (total objects), /Root (document catalog), and /Info (metadata).
        """
        print("트레일러(trailer) 딕셔너리를 파싱합니다.")
        trailer_start = self.raw_pdf.rfind(b'trailer', 0, xref_offset + len(b'trailer') + 10)
        trailer_raw = self.raw_pdf[trailer_start:]
        
        # 간단한 파싱: << 와 >> 사이의 내용을 추출
        dict_match = re.search(b'<<(.*?)>>', trailer_raw, re.DOTALL)
        if not dict_match:
            print("오류: 트레일러 딕셔너리를 찾을 수 없습니다.")
            return None
        
        trailer_content = dict_match.group(1)
        # /Root 객체 참조를 찾습니다. 예: /Root 1 0 R
        root_ref_match = re.search(b'/Root\s+(\d+)\s+(\d+)\s+R', trailer_content)
        if root_ref_match:
            obj_num = int(root_ref_match.group(1))
            gen_num = int(root_ref_match.group(2))
            print(f"문서의 루트(Root) 객체: {obj_num} {gen_num} R")
            return {'/Root': (obj_num, gen_num)}
        return None

    def find_obj(self, obj_num, gen_num=0):
        """
        5. Finds and returns the raw content of an indirect object.
        ISO 32000-1:2008, 7.3.10 "Indirect Objects" defines the structure:
        '<obj_num> <gen_num> obj' ... 'endobj'
        We use the offset from the xref table to locate the object.
        """
        if (obj_num, gen_num) not in self.xref:
            print(f"오류: 객체 ({obj_num}, {gen_num})를 xref 테이블에서 찾을 수 없습니다.")
            return None
        
        offset = self.xref[(obj_num, gen_num)]
        print(f"객체 {obj_num} {gen_num}을(를) 오프셋 {offset}에서 찾습니다.")
        
        # 해당 오프셋부터 'endobj'까지의 데이터를 찾습니다.
        obj_data = self.raw_pdf[offset:]
        endobj_pos = obj_data.find(b'endobj')
        if endobj_pos == -1:
            print(f"오류: 객체 {obj_num} {gen_num}의 'endobj'를 찾을 수 없습니다.")
            return None
            
        # 'obj' 키워드 이후부터 'endobj' 키워드 이전까지의 내용이 실제 객체 데이터입니다.
        obj_content_with_header = obj_data[:endobj_pos]
        # 'obj' 키워드와 개행문자(CRLF 또는 LF)를 제거합니다.
        obj_keyword_pos = obj_content_with_header.find(b'obj')
        obj_content = obj_content_with_header[obj_keyword_pos+3:].strip()
        
        print(f"--- 객체 {obj_num} {gen_num} 내용 시작 ---")
        # UTF-8로 디코딩 시도, 실패 시 바이트 문자열 그대로 출력
        try:
            print(obj_content.decode('utf-8', errors='ignore'))
        except:
            print(obj_content)
        print(f"--- 객체 {obj_num} {gen_num} 내용 종료 ---")
        return obj_content

    def parse(self):
        """
        [추가 기능] PDF 파싱을 위한 전체 프로세스를 순서대로 실행합니다.
        This is the main orchestration function to parse the PDF file.
        """
        print("PDF 파싱을 시작합니다.")
        # 1. startxref 찾기
        xref_offset = self.find_startxref()
        if xref_offset is None:
            return

        # 2. xref 테이블 파싱하기 (증분 업데이트가 있다면 /Prev를 따라가야 하지만, 여기서는 마지막 xref만 파싱)
        self.get_xref(xref_offset)
        
        # 3. trailer 파싱하기
        trailer = self.get_trailer(xref_offset)
        if trailer is None:
            return

        # 4. Root 객체 찾기
        if '/Root' in trailer:
            root_obj_num, root_gen_num = trailer['/Root']
            print("\n루트 객체 내용을 확인합니다.")
            self.find_obj(root_obj_num, root_gen_num)
        
        print("\nPDF 파싱이 완료되었습니다.")