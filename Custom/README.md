# PDF의 정의

Portable Document Format
어떤 환경(운영체제, 소프트웨어)에서든 동일한 시각적 결과물(글꼴, 이미지, 그래픽 등)을 보장하는 것을 핵심 목적으로 설계된 디지털 문서 형식입니다.

> This document specifies a digital form for representing electronic documents to enable users to exchange and view electronic documents independent of the environment in which they were created or the environment in which they are viewed or printed.
> 
- **플랫폼 독립성 (Platform Independence)**: 문서를 생성한 특정 소프트웨어나 하드웨어, 운영체제에 종속되지 않습니다.
- **시각적 무결성 (Visual Integrity)**: 문서의 레이아웃, 글꼴, 색상, 이미지 등 모든 시각적 요소가 어떤 환경에서도 원본과 동일하게 유지됩니다.

# PDF의 핵심 구성 요소

1. 객체(Objects): PDF를 구성하는 가장 기본적인 데이터 단위입니다. 숫자, 문자열, 배열, 딕셔너리 등 다양한 유형의 객체가 존재하며, 객체의 조합으로 문서의 구조와 내용이 결정됩니다.
2. 파일 구조(File Structure): 헤더(Header), 바디(Body), 상호 참조 테이블(Cross-reference Table), 트레일러(Trailer)의 네 부분으로 구성되어 파일의 전체적인 구조를 이룹니다. 이를 통해 특정 부분을 빠르고 효율적으로 읽을 수 있습니다.
3. 콘텐츠 스트림(Content Streams): 페이지에서 텍스트나 그래픽을 그리는 방법을 기술하는 명령어의 연속입니다.
4. 그래픽 상태(Graphics State): 선 굵기, 색상, 클리핑 경로 등 그래픽 객체를 렌더링하는 데 사용되는 매개변수들을 정의합니다.

---

## 1. 객체 (Objects)

PDF 문서는 몇 가지 기본적인 유형의 데이터 객체들로 구성된 데이터 구조이다. PDF는 8가지 기본 객체 유형을 지원한다.

> A PDF document is a data structure composed from a small set of basic types of data objects. ... PDF supports eight basic object types.
> 

객체는 파일 내에서 두 가지 방식으로 표현될 수 있습니다.

1. 직접 객체(Direct Object): 객체의 값이 코드에 직접적으로 표현됩니다.
2. 간접 객체(Indirect Object): 객체에 고유한 식별자(Object Identifier)를 부여하여 다른 곳에서 참조할 수 있도록 만듭니다. 데이터 재사용과 파일 구조 관리에 필수적이며, `[객체 번호] [세대 번호] obj` 키워드로 시작하고 `endobj` 키워드로 끝납니다. 이를 통해 글꼴을 일괄로 수정할 수 있습니다.

1-1. 8가지 기본 객체 유형

1. 불리언 객체 (Boolean Objects): true, false
2. 숫자 객체 (Numeric Objects): 정수, 실수
3. 문자열 객체 (String Objects): 리터럴 문자열(Literal String)-`()` 로 묶어 표현, 16진수 문자열(Hexadecimal String)-`<>` 로 묶어 16진수 두 자리로 표현
4. 이름 객체 (Name Objects): `/` 문자로 시작하는 고유한 식별자입니다. PDF에서 뭔가를 구분할 때 핵심적으로 사용됩니다.
5. 배열 객체 (Array Objects): `[]` 로 묶어서 사용합니다. 서로 다른 유형의 객체가 포함될 수 있습니다.
6. 딕셔너리 객체 (Dictionary Objects): 키-값 쌍의 집합입니다. 키는 반드시 '이름 객체'입니다. `<<>>` 로 묶어서 표현하며, PDF 문서 대부분의 고수준 구조(페이지, 글꼴, 주석 등)는 딕셔너리로 정의됩니다.
    
    ```
    << /Type /Page /Parent 3 0 R /MediaBox [ 0 0 612 792 ] >>
    
    ```
    
    > /Type, /Parent, /MediaBox가 키입니다. 3 0 R은 3번 간접 객체를 참조하라는 의미입니다.
    > 
7. 스트림 객체 (Stream Objects): 이미지 데이터, 페이지 콘텐츠 설명, 글꼴 파일 등 크기가 큰 데이터를 담는 데 사용됩니다. 스트림 = 딕셔너리 + `stream` 키워드 + 실제 데이터 바이트 + `endstream` 키워드로 구성되어 있습니다. 딕셔너리에는 스트림 데이터의 길이(`/Length`)나 압축 방식(`Filter`)과 같은 정보를 담습니다.
    
    ```
    << /Length 43 >>
    stream
    (43 바이트 데이터)
    endstream
    
    ```
    
8. 널 객체 (Null Objects): 값이 없거나 존재함을 나타내는 특수한 객체입니다. `null`

---

## 2. 파일 구조 (File Structure)

1. Header: PDF 버전을 명시하는 한 줄의 정보
    
    ### 헤더 (Header)
    
    PDF 파일의 가장 첫 번째 줄에 위치하며, 이 파일이 어떤 버전의 PDF 표준을 따르는지 명시합니다.
    
    - **형식**: `%PDF-버전번호` (예: `%PDF-1.7` 또는 `%PDF-2.0`)
        
        > The first line of a PDF file shall be a header consisting of the 5 characters %PDF– followed by a version number of the form 1.N, where N is a digit between 0 and 7.
        > 
        > 
        > **(번역)**: PDF 파일의 첫 번째 줄은 `%PDF-`라는 5개의 문자와 `1.N` 형태의 버전 번호로 구성된 헤더여야 합니다 (N은 0에서 7 사이의 숫자).
        > 
        > (참고: PDF 2.0의 경우 `%PDF-2.0`으로 표기됩니다.)
        > 
    
    또한, 표준은 헤더 바로 다음 줄에 주석(comment)으로 4개 이상의 8비트 이상 문자를 포함하여 이 파일이 이진(binary) 데이터임을 명시하도록 권장합니다. (예: `%\\E2\\E3\\CF\\D3`)
    
2. Body: 문서의 내용을 구성하는 객체들입니다. 대부분의 객체(텍스트, 이미지, 글꼴 등)가 포함됩니다.
    
    ### 바디 (Body)
    
    헤더 다음부터 상호 참조 테이블 전까지의 영역으로, PDF 문서의 실질적인 내용을 담고 있는 부분입니다. 여기에는 이전에 설명한 8가지 유형의 객체들(숫자, 문자열, 딕셔셔너리, 스트림 등)이 간접 객체(indirect object) 형태로 포함됩니다.
    
    - **구성**: `[객체번호] [세대번호] obj ... endobj` 형태로 정의된 간접 객체들의 연속입니다.
        
        > The body of a PDF file shall consist of a sequence of indirect objects, which represent the content of a document.
        > 
        > 
        > **(번역)**: PDF 파일의 바디는 문서의 내용을 나타내는 간접 객체들의 연속으로 구성됩니다.
        > 
    
    이 객체들이 모여 페이지, 이미지, 글꼴, 목차 등 문서의 모든 요소를 정의합니다.
    
3. Cross-Reference Table: 파일 내 모든 간접 객체의 위치를 담고 있는 색인입니다.
    
    ### 상호 참조 테이블 (Cross-Reference Table)
    
    파일 내 모든 간접 객체의 위치를 빠르게 찾을 수 있도록 하는 색인(index)입니다. 각 항목(entry)은 객체의 바이트 위치(byte offset), 세대 번호(generation number), 그리고 사용 중인지 여부(in-use or free)를 나타냅니다.
    
    - **시작 키워드**: `xref`
    - **구조**: `xref` 키워드로 시작하여, 객체 번호 범위와 각 객체에 대한 18바이트(PDF 1.4 이전) 또는 20바이트(PDF 1.5 이후) 크기의 항목들로 구성됩니다.
        
        > The cross-reference table contains information that permits random access to indirect objects within the file, so that the entire file need not be read to locate any particular object. The table shall contain a one-line entry for each indirect object...
        > 
        > 
        > **(번역)**: 상호 참조 테이블은 파일 내의 간접 객체에 대한 임의 접근(random access)을 허용하는 정보를 포함하므로, 특정 객체를 찾기 위해 전체 파일을 읽을 필요가 없습니다. 이 테이블은 각 간접 객체에 대한 한 줄짜리 항목을 포함해야 합니다...
        > 
    
    PDF 1.5 버전부터는 상호 참조 정보를 압축된 스트림(cross-reference stream) 형태로 저장하여 파일 크기를 줄일 수도 있습니다.
    
4. Trailer: PDF 리더가 파일을 읽기 시작하는 지점입니다. Cross-Reference의 위치와 문서의 최상위 객체(루트 객체)에 대한 정보를 포함합니다.
    
    ### 트레일러 (Trailer)
    
    PDF 파일의 맨 끝부분에 위치하며, PDF 리더가 파일을 처리하기 위해 필요한 핵심 정보를 제공합니다. PDF 리더는 파일의 끝에서부터 `startxref`를 찾아 트레일러를 먼저 읽고, 그 정보를 바탕으로 상호 참조 테이블과 문서의 나머지 부분을 해석합니다.
    
    - **주요 정보**:
        - `startxref`: 파일의 마지막에 위치하며, 상호 참조 테이블의 시작 위치(byte offset)를 알려줍니다.
        - `trailer` 딕셔너리:
            - `/Size`: 파일에 포함된 총 객체 수입니다.
            - `/Root`: 문서의 최상위 객체인 **카탈로그 딕셔너리(Catalog Dictionary)**를 가리키는 간접 참조입니다. 이 객체로부터 문서의 모든 페이지 트리와 다른 구조에 접근할 수 있습니다.
            - 기타 문서 정보(`Info`), 암호화 정보(`Encrypt`) 등이 포함됩니다.
        
        > The trailer of a PDF file enables a conforming reader to quickly find the cross-reference table and certain special objects. Conforming readers should read a PDF file from its end.
        > 
        > 
        > **(번역)**: PDF 파일의 트레일러는 표준을 준수하는 리더가 상호 참조 테이블과 특정 특수 객체들을 빠르게 찾을 수 있도록 합니다. 표준 리더는 PDF 파일을 끝에서부터 읽어야 합니다.
        > 

---

## 3. 콘텐츠 스트림 (Content Stream)

콘텐츠 스트림은 **페이지나 다른 그래픽 요소의 모양(appearance)을 기술하는 일련의 명령어 시퀀스**입니다. PDF에서 화면에 보이는 모든 텍스트, 도형, 이미지는 콘텐츠 스트림에 담긴 명령어들을 순차적으로 실행한 결과물입니다.

이는 그래픽을 그리는 절차를 담은 하나의 작은 프로그램 또는 스크립트와 유사합니다. 이 명령어는 **피연산자(operand)**와 **연산자(operator)**의 조합으로 구성됩니다.

- **피연산자 (Operand)**: 연산자가 사용할 값입니다. 좌표, 숫자, 이름 객체 등이 해당됩니다.
- **연산자 (Operator)**: 특정 그래픽 작업을 수행하는 명령어입니다. 예를 들어 선을 긋거나, 텍스트를 표시하는 등의 작업을 지시합니다.

> A content stream is a stream object whose data consists of a sequence of instructions describing the graphical elements to be painted on a page. The instructions are represented as a sequence of objects and operators.
> 
> 
        > **(번역)**: 콘텐츠 스트림은 페이지에 그려질 그래픽 요소를 기술하는 명령어 시퀀스로 구성된 데이터 스트림 객체입니다. 이 명령어들은 객체와 연산자의 시퀀스로 표현됩니다.
> 

```
BT                   // 텍스트 객체를 시작 (Begin Text)
  /F1 12 Tf          // 피연산자: /F1(글꼴 리소스 이름), 12(크기), 연산자: Tf(글꼴 설정)
  72 720 Td          // 피연산자: 72, 720(x,y 좌표), 연산자: Td(텍스트 위치 이동)
  (Hello, World!) Tj // 피연산자: (Hello, World!)(문자열), 연산자: Tj(텍스트 표시)
ET                   // 텍스트 객체를 종료 (End Text)

```

---

## 4. 그래픽 상태 (Graphic State)

**그래픽 상태**란 콘텐츠 스트림 내의 특정 시점에서, **그래픽 연산자(operator)가 그림을 그리는 방식에 영향을 미치는 모든 매개변수(parameter)의 집합**을 의미합니다.

가장 쉬운 비유는 **화가의 팔레트와 붓의 상태**입니다. 그림을 그리기 직전, 화가는 어떤 색의 물감을 쓸지, 붓의 굵기는 어느 정도로 할지, 캔버스를 똑바로 둘지 기울여서 그릴지를 모두 결정합니다. 이 모든 '현재의 설정 값'이 바로 그래픽 상태입니다.

콘텐츠 스트림의 연산자들은 단순히 도형을 그리는 것뿐만 아니라, 이 그래픽 상태를 변경하는 역할도 수행합니다. 예를 들어, `w` 연산자는 선의 굵기를 변경하고, `rg` 연산자는 선의 색상을 변경합니다. 한번 변경된 그래픽 상태는 다시 변경되거나 복원되기 전까지 모든 후속 그리기 작업에 계속해서 영향을 미칩니다.

**그래픽 상태의 주요 매개변수**

- **CTM (Current Transformation Matrix)**: 현재 변환 행렬. 좌표 시스템을 변환하여 그래픽 객체의 크기 조절(scaling), 회전(rotation), 이동(translation), 기울이기(skewing)를 제어합니다.
- **색상 (Colour)**: 선을 그리는 색상(stroking color)과 영역을 채우는 색상(nonstroking color)을 별도로 가집니다.
- **텍스트 상태 (Text State)**: 텍스트 렌더링에 관련된 모든 파라미터입니다.
    - 글꼴(font) 및 크기(size)
    - 글자 간격(character spacing), 단어 간격(word spacing), 줄 간격(leading)
- **선 그리기 매개변수 (Line-Drawing Parameters)**:
    - 선 굵기 (Line width)
    - 선 끝 모양 (Line cap style): 끝이 뭉툭한지, 둥근지, 사각형인지 등.
    - 선 연결 모양 (Line join style): 선들이 만나는 지점을 뾰족하게 할지, 둥글게 할지 등.
    - 점선 패턴 (Dash pattern)
- **클리핑 경로 (Clipping Path)**: 그리기가 허용되는 영역을 제한하는 경로입니다. 이 경로 바깥에 그려지는 모든 것은 보이지 않습니다.
    
    ### 그래픽 상태 스택: 상태의 저장과 복원
    
    복잡한 그래픽을 그리다 보면, 특정 부분만 잠시 다른 설정(예: 다른 색상이나 굵기)으로 그린 뒤 원래 설정으로 돌아와야 할 때가 많습니다. 이를 위해 PDF는 **그래픽 상태 스택(Graphics State Stack)**이라는 강력한 메커니즘을 제공합니다.
    
    이는 두 가지 연산자로 제어됩니다.
    
    - **`q` (Save Graphics State)**: 현재의 그래픽 상태 전체를 스택에 **저장(push)**합니다.
    - **`Q` (Restore Graphics State)**: 스택에서 가장 최근에 저장된 그래픽 상태를 **꺼내와(pop)** 현재의 그래픽 상태로 복원합니다.
    
    > The graphics state may be saved and later restored. Saving the graphics state pushes a copy of the entire graphics state onto a stack. Restoring the graphics state pops the top element from the stack and copies it into the current graphics state.
    > 
    
    ```
    ... 현재 그래픽 상태: 검은색, 선 굵기 1 ...
    q                   % 1. 현재 그래픽 상태(검은색, 굵기 1)를 스택에 저장
    2 w                 % 2. 선 굵기를 2로 변경
    1 0 0 rg            % 3. 선 색상을 빨간색으로 변경
    ... (여기에 빨간색, 굵기 2인 선으로 도형을 그림) ...
    Q                   % 4. 스택에서 저장했던 상태를 복원
    ... 이제 그래픽 상태는 다시 검은색, 선 굵기 1로 돌아옴 ...
    
    ```
    
    ---
    
    이러한 특징으로 인해 좌표 구조 없이 문자열만으로는 띄어쓰기인지, 단락 구분인지 알 수 없습니다.
    표와 같은 자료도 좌표 구조를 모르면 파악하기 힘듭니다.

---

## 목표

**PDF를 라이브러리 없이 직접 다뤄보고, 그 구조을 이해하여, 추후 PDF Parser Library를 분석할 때 도움이 되고자 합니다.**

실습의 편의를 위해 표나 그림이 없고 간단하고 짧은 문장 중 pdf와 txt 두 형식 모두로 제공되는 파일을 찾았습니다. 

> 사용한 pdf와 txt 파일
> 
> 
> [방정환-제일짧은동화.pdf](attachment:7e6c6407-8339-40d9-aa8b-127c444c4f23:방정환-제일짧은동화.pdf)
> 
> [방정환-제일짧은동화.txt](attachment:df635a5d-4556-4c8e-9fc9-f8aba54fff65:방정환-제일짧은동화.txt)
> 

```python
pdf_path = "./Data/방정환-제일짧은동화.pdf"
raw_pdf = None

with open(pdf_path, "rb") as file:
    raw_pdf = file.read()

print(raw_pdf)

```

너무 길어서 출력은 txt 파일로 대신합니다.

[output.txt](attachment:e9f16df5-24cc-4db1-b524-08ec779bf684:output.txt)

```
len(raw_pdf)

```

> 135514
> 

함께 제공되는 txt 파일을 가져와 길이를 측정하면 다음과 같습니다.

```
txt_path = "./Data/방정환-제일짧은동화.txt"

with open(txt_path, "r", encoding="utf-8") as f:

    txt_content = f.read()

print("텍스트 파일의 길이:", len(txt_content))

```

> 텍스트 파일의 길이: 1185
> 

같은 내용을 담고 있지만 PDF가 TEXT파일보다 압도적으로 많은 데이터(정보)를 포함하고 있음을 알 수 있습니다.

이를 해석하기 위해 PDF View가 해석하는 방식 그대로 진행해보았습니다.

1. PDF의 끝에서 `startxref` 키워드 찾기

```python
startxref_pos = raw_pdf.find(b"startxref")

if startxref_pos != -1:

    print(f"'startxref'의 위치: {startxref_pos}")

    print(raw_pdf[startxref_pos:startxref_pos+40].decode(errors="replace"))

else:

    print("'startxref'를 찾을 수 없습니다.")

```

> 'startxref'의 위치: 135492
startxref
135042
%%EOF
> 

2. `startxref`가 알려준 135042 바이트 위치에서 `xref` 키워드 찾기

```python
offset = 135042

if offset < len(raw_pdf):

    snippet = raw_pdf[offset:offset+20]  # xref가 포함될 수 있는 범위만큼 추출

    if b"xref" in snippet:

        print(f"{offset} 바이트 위치에 'xref' 키워드가 존재합니다.")

    else:

        print(f"{offset} 바이트 위치에 'xref' 키워드가 존재하지 않습니다.")

else:

    print(f"raw_pdf의 길이가 {offset} 바이트보다 짧아서 확인할 수 없습니다.")

```

> 135042 바이트 위치에 'xref' 키워드가 존재합니다.
> 

- 맥락 확인을 위해서 ±50 바이트씩 추출

```
# 135492 바이트 위치를 기준으로 앞뒤 50바이트씩 총 100바이트를 추출하여 xref 키워드 주변을 출력합니다.

offset = 135042

context_size = 50

start = max(0, offset - context_size)

end = min(len(raw_pdf), offset + context_size)

snippet = raw_pdf[start:end]

print(snippet.decode(errors="replace"))

```

> /CreationDate (D:20100217194401+09'00') >> endobj xref 0 16 0000000000 65535 f 0000134702 00000 n
> 

실제로 raw_pdf의 값을 확인해보면 아래와 같이 `xref` 키워드를 찾을 수 있습니다.

![Pasted image 20251005220744.png](./images/x)

제일 아래에 존재하는 startxref 135042 %%EOF
스크린샷 기준 위에서 두 번째 줄에 존재하는 xref 0 16 /CreatuinDate ...

어디까지가 xref 객체의 영역인가요? → `trailer` 키워드 앞까지입니다.
직접 확인해보면 `xref`의 구간은 다음과 같습니다.

```
xref
0 16
0000000000 65535 f
0000134702 00000 n
0000131544 00000 n
0000000015 00000 n
0000130751 00000 n
0000000124 00000 n
0000002722 00000 n
0000002786 00000 n
0000002895 00000 n
0000003612 00000 n
0000003676 00000 n
0000130253 00000 n
0000130446 00000 n
0000130894 00000 n
0000131605 00000 n
0000134768 00000 n

```

`xref` 키워드는 "상호 참조 테이블" 섹션을 의미합니다.

- 앞의 10자리 숫자는 Byte Offset으로 해당 객체가 시작되는 위치를 의미합니다.
- 뒤의 5자리 숫자는 생성 번호로, 수정되거나 재사용되면 증가합니다. 지금은 새로 만든 파일이라 0입니다.
- 마지막 문자는 '상태'를 의미합니다. f = 사용 가능(자유 객체, 삭제된 객체), n = 사용 중

3. 이제 `trailer` dictionary에서 객체를 직접 읽고 해석합니다

```
trailer
<</Size 16/Root 1 0 R
/Info 15 0 R
/ID[<B1192FB4C45F4c6aA86A3A5E8C7C51D6><B1192FB4C45F4c6aA86A3A5E8C7C51D6>]
>>

```

- Size는 16입니다 → 16개의 객체로 구성된 파일입니다. → xref에 16개의 객체가 있었습니다.
- Root는 객체번호 1, 생성 번호 0인 객체입니다 → xref의 `0000134702 00000 n`라는 것을 알 수 있습니다.
- Root 객체의 byte offset은 134702입니다. 해당 위치로 이동하면 다음과 같습니다.

```
offset = 134702

context_size = 100

start = max(0, offset - context_size)

end = min(len(raw_pdf), offset + context_size)

snippet = raw_pdf[start:end]

print(snippet.decode(errors="replace"))

```

> <?xpacket end='w'?> endstream endobj 1 0 obj << /Type /Catalog /Pages 2 0 R /Metadata 14 0 R >> endobj 15 0 obj
> 

직접 확인해보면 다음과 같습니다.

```
1 0 obj
<<
/Type /Catalog
/Pages 2 0 R
/Metadata 14 0 R
>>
endobj
15 0 obj
<<
/Creator <FEFF0065007A0050004400460020004200750069006C00640065007200200032003000300036>
/ModDate (D:20100217194401+09\\'00\\')
/Producer <FEFF0065007A0050004400460020004200750069006C00640065007200200032003000300036>
/CreationDate (D:20100217194401+09\\'00\\')
>>
endobj

```

PDF의 객체는 obj로 시작하고 endobj로 끝을 표시합니다.

---

객체를 더 편하게 확인하기 위해서 라이브러리를 만들어보았습니다.

[첫 번째 라이브러리 코드 보기](s307_pdf4.py)

이를 통해 간단하게 객체를 탐지해보면 다음과 같습니다.

![image.png](./images/img1.png)

조금 자세히 확인하면 아래와 같습니다.

![image.png](./images/img2.png)

내용을 해석해서 객체를 짧게 정리하면 다음과 같습니다.

- Root : (1, 0) → Pages, Metadata
- Pages : (2, 0) 
  - Count 2 ⇒ 2페이지로 구성되어 있음을 의미
  - Kids[3 0 R 7 0 R] ⇒ 각 페이지를 이루는 객체를 의미. 1페이지 = 3번 객체, 2페이지 = 7번 객체
- Metadata : (14, 0)

자세한 분석을 위해 3번 객체를 확인하면 다음과 같습니다.

![image.png](./images/obj3.png)

해당 객체의 부모가 2번 객체임을 알 수 있습니다.

- MediaBox [0 0 595.2 841.92]는 A4 용지의 크기를 포인트 단위(pt)로 나타낸 것입니다.
- Contents는 내용을 의미합니다.
- Resources는 내용을 해석하기 위한 자원을 의미합니다.

Contents부터 확인해보면 다음과 같습니다.

![image.png](./images/obj5.png)

이런 값이 출력됩니다.

- q: 현재 그래픽 상태 저장
- j: 선 연결 스타일 설정
- J: 선 끝 모양 설정
- w: 선 굵기 설정
- RG: 획선 색상 설정
- rg: 비획선 색상 설정
- BT: 텍스트 객체 시작
- Tf: 글꼴 및 크기 설정
- Tz: 수평 스케일링 설정
- Tm: 텍스트 행렬 설정
- Tj: 텍스트 표시
- Td: 텍스트 위치 이동
- ET: BT 객체 종료
- Q: q로 저장한 상태 가져오기

() 내부의 값은 아직 디코딩되지 않은 값입니다. 해당 값을 어떻게 디코딩해야 하는지는 Resource에서 확인할 수 있습니다.

![image.png](./images/obj6.png)

6번 객체의 내용은 아래와 같습니다.

```
<<
/ProcSet [/PDF/Text]
/Font
<<
/F4 4 0 R
>>
>>
```

- **ProcSet [/PDF/Text]**: 기본적인 PDF 텍스트 그리기 기능을 사용함을 선언합니다.
- **Font**: 사용할 폰트 목록을 정의하는 딕셔너리입니다. 지금은 하나뿐입니다.
- **F4**: 단순한 Alias로 4번 객체를 지칭하는 변수라고 생각하면 됩니다.

그래서 확인해본 4번 객체는 아래와 같습니다.

```
<<
/Type /Font
/Subtype /Type0
/BaseFont /RVUPDB+BatangChe
/Encoding /Identity-H
/DescendantFonts [12 0 R]
/ToUnicode 13 0 R
>>
```

- **/Type /Font**: 이 객체가 폰트 객체임을 명시합니다.
- **/Subtype /Type0**: 이 폰트가 복합 폰트(2바이트 이상의 문자코드를 처리)임을 나타냅니다.
- **/BaseFont /RVUPDB+BatangChe**: 폰트의 PostScript 이름입니다. PDF의 바탕체 일부가 포함되었음을 알 수 있습니다.
- **/Encoding /Identity-H**: 인코딩 방식입니다. (무슨 의미인지 추가 학습 필요)
- **/DescendantFonts [12 0 R]**: 실제 글자 모양 데이터입니다. 12번 객체에 존재한다는 의미입니다.
- **/ToUnicode 13 0 R**: PDF 내부에서 사용하는 문자코드(CID)를 표준 유니코드로 변환하는 맵 객체를 의미합니다. → PDF에서 텍스트를 복사할 수 있는 이유

그래서 13번 객체도 확인해보면 다음과 같습니다.

```
/CIDInit /Procset findresource begin
12 dict begin
begincmap
/CMapType 2 def
1 begincodespacerange
<0000><ffff>
endcodespacerange
12 beginbfchar
<0cc9><2500>
<30be><be68>
...
<8d2c><8a71>
endbfchar
34 beginbfrange
<0683><06b8><0028>
<0b2a><0b2b><226a>
...
<29d2><29ee><b77c>
12 dict begin
begincmap
/CMapType 2 def
1 begincodespacerange
<0000><ffff>
endcodespacerange
12 beginbfchar
<0cc9><2500>
<30be><be68>
...
<8d2c><8a71>
endbfchar
34 beginbfrange
<0683><06b8><0028>
<0b2a><0b2b><226a>
...
<2a02><2ab3><b7ac>
1 begincodespacerange
<0000><ffff>
endcodespacerange
12 beginbfchar
<0cc9><2500>
<30be><be68>
...
<8d2c><8a71>
endbfchar
34 beginbfrange
<0683><06b8><0028>
<0b2a><0b2b><226a>
...
<29d2><29ee><b77c>
<2a02><2ab3><b7ac>
<3b67><c911>
<4172><cf1c>
...
<8d2c><8a71>
endbfchar
34 beginbfrange
<0683><06b8><0028>
<0b2a><0b2b><226a>
...
<491a><49de><d6c4>
endbfrange
endcmap
CMapName currentdict /CMap defineresource pop
end
end
```

- **/CIDInit /Procset findresource begin**: CMap을 처리하는 데 필요한 프로시저 세트를 초기화하는 PostScript 코드입니다.
- **12 dict begin**: CMap 정의를 위해 12개의 항목을 담을 수 있는 딕셔너리를 생성합니다.
- **begincmap**: CMap 정의의 시작을 표시하는 연산자입니다.
- **/CMapType 2 def**: CMap의 유형을 정의합니다. `Type 2`는 이 CMap이 `/ToUnicode` 항목에서 사용되어 문자 코드에서 유니코드로의 변환을 제공한다는 것을 의미합니다.
- **begincodespacerange / endcodespacerange**: 이 연산자 쌍은 유효한 문자 코드의 범위를 지정합니다.
- **<0000><ffff>**: 2바이트(16비트)로 표현할 수 있는 모든 코드, 즉 `0x0000`부터 `0xFFFF`까지를 유효한 문자 코드로 간주하겠다는 의미입니다.
- **beginbfchar / endbfchar**: 개별 문자 매핑 블록의 시작과 끝을 나타냅니다.
- **beginbfrange / endbfrange**: 문자 범위 매핑 블록의 시작과 끝을 나타냅니다.
- **endcmap**: `begincmap`으로 시작된 CMap 정의를 종료합니다.
- **CMapName ... pop**: 현재 정의된 이 CMap을 리소스로 등록하는 PostScript 코드입니다.
- **end / end**: `dict`와 `Procset` 정의를 각각 종료합니다.

이를 활용해서 실제로 사람이 읽을 수 있는 문자로 번역이 되는지 확인해보았습니다.

이를 위해 CMap을 활용한 디코딩 로직을 추가한 라이브러리를 만들어보았습니다.

[두 번째 라이브러리 코드 보기](s307_pdf6.py)
    

확장된 라이브러리를 통해 내용을 확인할 수 있었고, GUI로 간단하게 출력도 할 수 있었습니다.

![image.png](./images/library2-obj5-decode.png)

![image.png](./images/library2-output.png)

![image.png](./images/break_gui.png)

이를 통해 간단하게 PyPDF와 비슷한 출력을 만들 수 있는 PDF parser를 만들 수 있었습니다.

![image.png](./images/pypdf.png)

이를 통해 PyPDF2는 우리가 원하는 좌표 데이터를 반영하지 못함을 확인할 수 있습니다.

지금은 간단한 PDF 파일이라 쉽게 확인할 수 있었지만, 표나 그림의 경우 더 어려울 것으로 예상됩니다.

그리하여 다음에는 표와 그림을 어떻게 PDF에서 처리하는지 알아보고, 이를 적용하여 실제로 GUI에서 출력해보도록 하겠습니다.

그리고 지금 만든 GUI는 좌표를 제대로 계산하지 못한다는 문제가 있습니다.

가변 문자 크기와 복합 폰트가 원인일 수 있으므로, 이에 대한 학습과 분석이 필요합니다.

실제로 표현되는 PDF는 다음과 같습니다.

![image.png](./images/target_pdf.png)

지금은 단순히 한문 순서와 대괄호의 차이이지만, 이러한 오차가 정확도의 차이를 만들 수 있습니다.

그렇기에 이를 해결하는 PDF parser를 찾거나 만들어, 정확도 99%를 충족하도록 하고자 합니다.