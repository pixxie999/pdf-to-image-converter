import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import fitz  # PyMuPDF 라이브러리
from PIL import Image

def select_pdf_file():
    """PDF 파일 선택 다이얼로그를 엽니다."""
    filepath = filedialog.askopenfilename(
        title="PDF 파일 선택",
        filetypes=(("PDF files", "*.pdf"), ("All files", "*.*"))
    )
    if filepath:
        pdf_path_var.set(filepath)

def select_save_folder():
    """저장할 대상 폴더 선택 다이얼로그를 엽니다."""
    folderpath = filedialog.askdirectory(title="저장할 폴더 선택")
    if folderpath:
        save_folder_var.set(folderpath)

def toggle_custom_entry():
    """사용자 지정 이름 입력칸의 활성화/비활성화 상태를 전환합니다."""
    if filename_mode_var.get() == "custom":
        custom_name_entry.config(state="normal")
    else:
        custom_name_entry.config(state="disabled")

def get_unique_filename(folder, filename):
    """(원본 이름용) 동일한 파일명이 존재할 경우 이름 뒤에 (1), (2) 등을 붙여 고유하게 만듭니다."""
    name, ext = os.path.splitext(filename)
    counter = 1
    unique_filename = filename
    
    while os.path.exists(os.path.join(folder, unique_filename)):
        unique_filename = f"{name}({counter}){ext}"
        counter += 1
        
    return unique_filename

def get_next_custom_index(folder, prefix):
    """(사용자 지정용) 폴더 내에 '접두사_숫자' 패턴의 파일 중 가장 큰 숫자를 찾아 +1을 반환합니다."""
    max_idx = 0
    # 파일명 형식이 "지정이름_숫자.확장자" 인 것을 찾는 정규표현식
    pattern = re.compile(rf"^{re.escape(prefix)}_(\d+)(?:\.[^.]+)?$")
    
    for filename in os.listdir(folder):
        match = pattern.match(filename)
        if match:
            idx = int(match.group(1))
            if idx > max_idx:
                max_idx = idx
                
    return max_idx + 1

def convert_pdf_to_images():
    """PDF를 읽고 각 페이지를 이미지로 변환하여 저장합니다."""
    pdf_file = pdf_path_var.get()
    save_folder = save_folder_var.get()
    img_format = format_var.get()  # JPG, PNG, WebP
    mode = filename_mode_var.get()  # original, custom
    custom_prefix = custom_prefix_var.get().strip()

    # 입력값 검증
    if not pdf_file or not os.path.exists(pdf_file):
        messagebox.showwarning("경고", "유효한 PDF 파일을 선택해주세요.")
        return
    if not save_folder or not os.path.exists(save_folder):
        messagebox.showwarning("경고", "유효한 저장 폴더를 설정해주세요.")
        return
    if mode == "custom" and not custom_prefix:
        messagebox.showwarning("경고", "사용자 지정 파일명을 입력해주세요.")
        return

    try:
        # PDF 문서 열기
        doc = fitz.open(pdf_file)
        total_pages = len(doc)
        
        if total_pages == 0:
            messagebox.showinfo("알림", "PDF 파일에 변환할 페이지가 없습니다.")
            return

        # 원본 PDF 파일명 추출 (확장자 제외)
        pdf_base_name = os.path.splitext(os.path.basename(pdf_file))[0]
        ext = f".{img_format.lower()}"

        # 사용자 지정 모드일 경우 폴더 내 기존 최대 숫자를 찾아 시작 인덱스 설정
        if mode == "custom":
            custom_index = get_next_custom_index(save_folder, custom_prefix)

        # 로그 초기화
        log_text.config(state=tk.NORMAL)
        log_text.delete(1.0, tk.END)
        log_text.insert(tk.END, f"변환 시작: 총 {total_pages} 페이지\n\n")

        success_count = 0

        for page_num in range(total_pages):
            page = doc.load_page(page_num)
            
            # 해상도 조절 (zoom=2.0은 144 DPI로 선명하게 저장됨, 품질을 더 높이려면 3.0 등으로 수정 가능)
            zoom = 2.0
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)
            
            # PyMuPDF 픽스맵 데이터를 Pillow 이미지 객체로 변환
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            # 파일명 결정 로직
            if mode == "original":
                # 원본파일명_페이지번호 형식
                base_filename = f"{pdf_base_name}_{page_num + 1}{ext}"
                filename = get_unique_filename(save_folder, base_filename)
            else:
                # 사용자지정명_순차증가 번호 형식
                filename = f"{custom_prefix}_{custom_index}{ext}"
                custom_index += 1

            save_path = os.path.join(save_folder, filename)
            
            # 이미지 파일 저장 (Pillow가 포맷에 맞춰 자동 처리)
            img.save(save_path, format=img_format.upper())
            
            # 로그 출력 및 실시간 GUI 갱신
            log_text.insert(tk.END, f"[성공] {page_num + 1} page -> {filename}\n")
            log_text.see(tk.END)
            app.update()
            
            success_count += 1

        log_text.config(state=tk.DISABLED)
        messagebox.showinfo("완료", f"총 {success_count}개 페이지의 이미지 변환이 완료되었습니다.")

    except Exception as e:
        messagebox.showerror("에러", f"변환 중 예상치 못한 오류가 발생했습니다:\n{e}")

# === GUI 레이아웃 설정 ===
app = tk.Tk()
app.title("PDF 이미지 변환기 (PDF to Image Converter)")
app.geometry("550x580")
app.resizable(False, False)

pdf_path_var = tk.StringVar()
save_folder_var = tk.StringVar()
format_var = tk.StringVar(value="PNG")       # 기본 포맷: PNG
filename_mode_var = tk.StringVar(value="original") # 기본 파일명: 원본사용
custom_prefix_var = tk.StringVar()

# 1. PDF 파일 선택
tk.Label(app, text="1. PDF 파일 선택", font=("Arial", 10, "bold")).pack(anchor="w", padx=15, pady=(15, 5))
frame1 = tk.Frame(app)
frame1.pack(fill="x", padx=15)
tk.Entry(frame1, textvariable=pdf_path_var, state="readonly").pack(side="left", fill="x", expand=True)
tk.Button(frame1, text="파일 찾기", command=select_pdf_file).pack(side="right", padx=(10, 0))

# 2. 저장 폴더 설정
tk.Label(app, text="2. 이미지 저장 폴더 설정", font=("Arial", 10, "bold")).pack(anchor="w", padx=15, pady=(15, 5))
frame2 = tk.Frame(app)
frame2.pack(fill="x", padx=15)
tk.Entry(frame2, textvariable=save_folder_var, state="readonly").pack(side="left", fill="x", expand=True)
tk.Button(frame2, text="폴더 선택", command=select_save_folder).pack(side="right", padx=(10, 0))

# 3. 변환 포맷 설정 (확장자 선택)
tk.Label(app, text="3. 변환할 이미지 포맷 선택", font=("Arial", 10, "bold")).pack(anchor="w", padx=15, pady=(15, 5))
frame_format = tk.Frame(app)
frame_format.pack(fill="x", padx=15)
for fmt in ["PNG", "JPG", "WebP"]:
    tk.Radiobutton(frame_format, text=fmt, variable=format_var, value=fmt).pack(side="left", padx=(0, 20))

# 4. 파일명 설정
tk.Label(app, text="4. 저장될 파일명 설정", font=("Arial", 10, "bold")).pack(anchor="w", padx=15, pady=(15, 5))
frame3 = tk.Frame(app)
frame3.pack(fill="x", padx=15)

tk.Radiobutton(frame3, text="원본 파일명_페이지번호", variable=filename_mode_var, value="original", command=toggle_custom_entry).pack(side="left")
tk.Radiobutton(frame3, text="사용자 지정:", variable=filename_mode_var, value="custom", command=toggle_custom_entry).pack(side="left", padx=(15, 5))

custom_name_entry = tk.Entry(frame3, textvariable=custom_prefix_var, state="disabled", width=15)
custom_name_entry.pack(side="left", fill="x", expand=True)
tk.Label(frame3, text="_1, _2... 형태로 순차 증가", font=("Arial", 8), fg="gray").pack(side="left", padx=(5, 0))

# 5. 실행 버튼
tk.Button(app, text="PDF를 이미지로 변환 시작", command=convert_pdf_to_images, bg="#2196F3", fg="white", font=("Arial", 11, "bold")).pack(pady=25, ipadx=15, ipady=5)

# 6. 진행 상황 로그
tk.Label(app, text="진행 상황 로그", font=("Arial", 9)).pack(anchor="w", padx=15)
log_text = tk.Text(app, height=10, state=tk.DISABLED, bg="#F5F5F5")
log_text.pack(fill="both", expand=True, padx=15, pady=(0, 15))

app.mainloop()
