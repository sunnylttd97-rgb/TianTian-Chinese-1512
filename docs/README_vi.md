# 天天華語 Tiantian Chinese

Ứng dụng web học tiếng Hoa phồn thể và luyện thi TOCFL, viết hoàn toàn bằng Python với [Reflex](https://reflex.dev). Giao diện phong cách Đài Loan (giấy dó, gỗ, song cửa 步步錦, con dấu) với màu chủ đạo tím và linh vật gấu đen Đài Loan. Phần AI dùng Google Gemini, gọi từ máy chủ nên khóa không bao giờ lộ ra trình duyệt. Cài được như một app trên điện thoại (PWA).

## Tính năng

| Mục | Nội dung |
|---|---|
| 學 Học | 112 bài theo 7 cấp (Pre-A1 đến C2), mỗi bài có từ vựng, hội thoại, bài đọc, ngữ pháp và luyện tập. Mỗi từ và câu ví dụ có nút nghe phát âm chuẩn. |
| 典 Từ điển | Tra từ, câu hoặc cả đoạn bằng cách gõ, **nói vào micro** (tiếng Trung hoặc tiếng mẹ đẻ), **viết tay** (mạng CNN tự huấn luyện, đúng 94,9% ở lần đoán đầu, 98,9% trong 5 gợi ý) hay **chụp ảnh chữ**. Câu tiếng Trung được tách từ và dịch; câu tiếng Việt, tiếng Anh… được AI dịch sang tiếng Trung phồn thể kèm pinyin. |
| 樹 Trồng cây | Học theo lịch lặp lại ngắt quãng, cây mai lớn dần từ hạt đến ra hoa kết trái. Có huấn luyện viên AI và **Lộ trình riêng** (xếp lớp thích ứng, từ hay sai, từ sắp quên, dự báo, kế hoạch 7 ngày). |
| 師 Gia sư AI | Ba phần: **Trò chuyện cùng Gia sư** (như ứng dụng Gemini: nhắn tin hoặc nói chuyện bằng giọng nói, người học tự chọn chủ đề), **Chỉnh sửa phát âm** (chấm từng chữ, đường thanh điệu), **Cải thiện kỹ năng viết** (chấm theo tiêu chí TOCFL, sửa lỗi). |
| 考 Thi thử | Đề mẫu nguyên văn Band A đề 1 (nghe + đọc, file nghe gốc), Band B đề 1 (nghe + đọc), Band C đề 1 (đọc); đề có sẵn và đề mới do Gemini soạn. Thi thật tính giờ, chấm điểm, AI giải thích từng câu. |
| Mô hình tự huấn luyện | Notebook `dli/handwriting_cnn.ipynb` huấn luyện CNN nhận dạng 1.403 chữ viết tay theo quy trình khóa NVIDIA DLI. Người dùng có thể bật **Góp dữ liệu để cải thiện AI** ở trang Tài khoản (mặc định tắt) để app lưu chữ viết tay có nhãn và kết quả phát âm, dùng `tools/export_contrib.py` để huấn luyện lại. |
| Tài khoản | Đăng nhập Google hoặc liên kết qua email (không mật khẩu), đồng bộ tiến độ giữa các máy, xóa tài khoản ngay trong app. Không đăng nhập vẫn dùng được, tiến độ lưu trong trình duyệt. |

Giao diện có 5 ngôn ngữ: tiếng Việt, English, Bahasa Indonesia, ภาษาไทย, Filipino.

## Chạy thử

**GitHub Codespaces.** Mở repo › Code › Codespaces › Create codespace. Thêm secret `GEMINI_API_KEY` ở github.com › Settings › Codespaces › Secrets. Trong Terminal chạy:

```bash
pip install -r requirements.txt
bash run.sh
```

Lần đầu mất khoảng 2–3 phút. Thấy `App running at` thì bấm **Open in Browser** (cổng 3000).

**Máy Mac.** Cần Python 3.10 trở lên.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # mở .env và điền khóa
bash run.sh
```

Mở http://localhost:3000.

## Bật tài khoản và đồng bộ (Supabase)

1. Vào [supabase.com](https://supabase.com) › project của bạn › **SQL Editor** › New query, dán toàn bộ file `supabase/tiantian_py.sql` rồi bấm **Run**. Lệnh này tạo bảng `progress` có phân quyền (mỗi người chỉ đọc và ghi được dữ liệu của mình) và hàm `delete_me` để người dùng tự xóa tài khoản.
2. **Authentication › Providers**
   - **Email**: bật (mặc định đã bật). Đăng nhập qua liên kết gửi vào email, không cần mật khẩu.
   - **Google**: bật, dán Client ID và Client Secret tạo ở [Google Cloud Console](https://console.cloud.google.com/apis/credentials) (OAuth client loại Web application, Authorized redirect URI là `https://<project>.supabase.co/auth/v1/callback`).
3. **Authentication › URL Configuration**: đặt **Site URL** là địa chỉ app (ví dụ `https://tiantian.onrender.com`) và thêm `https://tiantian.onrender.com/account` vào **Redirect URLs**. Khi chạy thử trên máy thêm cả `http://localhost:3000/account`.
4. **Project Settings › API**: chép **Project URL** và khóa **anon public** vào biến môi trường `SUPABASE_URL` và `SUPABASE_ANON_KEY`. Không bao giờ dùng khóa `service_role` cho app.

Bỏ trống hai biến này thì app tự chạy ở chế độ không tài khoản.

## Đưa lên mạng

App có máy chủ Python nên không chạy trên GitHub Pages. Cách gợi ý là **Render** với `Dockerfile` có sẵn.

1. render.com › New › Web Service › chọn repo › Runtime **Docker**.
2. Thêm biến môi trường: `GEMINI_API_KEY`, `REFLEX_SECRET_KEY` (chuỗi ngẫu nhiên từ 32 ký tự), `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `TT_CONTACT` (email liên hệ hiện trong Điều khoản và Quyền riêng tư).
3. Chọn gói có ít nhất 1 GB RAM (Reflex dựng giao diện lúc khởi động). Bấm Deploy, đợi khoảng 5 phút.
4. Cập nhật Site URL và Redirect URLs trong Supabase theo địa chỉ Render cấp.

Railway, Fly.io, Google Cloud Run cũng dùng được cùng `Dockerfile`. PWA và nhận dạng giọng nói cần HTTPS, các dịch vụ trên đều có sẵn.

## Biến môi trường

| Biến | Ý nghĩa |
|---|---|
| `GEMINI_API_KEY` | Bắt buộc cho các tính năng AI |
| `GEMINI_MODEL`, `GEMINI_MODEL_SMART` | Mô hình Gemini, mặc định `gemini-flash-latest` |
| `AI_DAILY_LIMIT` | Lượt AI mỗi người mỗi ngày, mặc định 80 |
| `AI_GLOBAL_LIMIT` | Tổng lượt AI mỗi ngày cho cả máy chủ (bảo vệ ngân sách), mặc định 5000 |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY` | Bật tài khoản và đồng bộ |
| `TT_CONTACT` | Email liên hệ trên trang pháp lý |
| `TT_OFFICIAL` | `1` (mặc định) bật đề mẫu nguyên văn, `0` tắt |
| `REFLEX_SECRET_KEY` | Chuỗi ngẫu nhiên khi triển khai thật |
| `GEMINI_IMAGE_MODEL` | Mô hình tạo ảnh cho đề thi |

Khóa chỉ đặt trong biến môi trường hoặc file `.env` (đã nằm trong `.gitignore`).

## Dịch nội dung còn thiếu

Từ vựng của 112 bài học và cấp B1 trở xuống đã có nghĩa tiếng Việt đầy đủ. Các từ cấp cao chưa thuộc bài học nào và nội dung cho tiếng Indonesia, Thái, Philippines dịch bằng Gemini:

```bash
python tools/translate.py vi             # nghĩa và câu ví dụ tiếng Việt còn thiếu (~8.000 từ)
python tools/translate.py id th fil      # từ, câu ví dụ, bài học cho 3 ngôn ngữ
```

Chạy lại bao nhiêu lần cũng được, chỉ dịch phần còn thiếu và lưu sau mỗi lô.

## Đề mẫu nguyên văn

Đề mẫu thuộc bản quyền của 國家華語測驗推動工作委員會 (SC-TOP), được đưa vào để luyện thi, không thu phí, và sẽ gỡ ngay khi bên giữ bản quyền yêu cầu (`TT_OFFICIAL=0`). Đáp án phần đọc và phần nghe Band B được giải tay vì bộ đề không kèm đáp án.

- `tools/build_a1.py`, `tools/build_bc.py`: dựng lại file đề từ PDF.
- `tools/solve_listening.py A1`: Gemini nghe file MP3 gốc để kiểm tra đáp án phần nghe.
- `tools/make_images.py A1`: tạo ảnh minh họa như ảnh chụp (có tính phí theo ảnh).

## Kiểm tra

```bash
pip install pytest
pytest -q
```

Kiểm tra đủ khóa giao diện ở 5 ngôn ngữ, đáp án đề thi hợp lệ, nghĩa tiếng Việt của bài học, chấm phát âm và gộp tiến độ khi đồng bộ. GitHub Actions tự chạy mỗi lần đẩy code.

## Cấu trúc

```
rxconfig.py            cấu hình Reflex
tt/tt.py               khai báo trang và thẻ <head> (PWA, mô tả)
tt/state.py            trạng thái chung, đăng nhập và đồng bộ, trang chủ, bài học, từ điển
tt/cloud.py            gọi Supabase (REST + RLS) và gộp tiến độ
tt/pages_learn.py      trang chủ, bài học (ghi âm chấm phát âm), từ điển
tt/pages_more.py       tài khoản, điều khoản, quyền riêng tư
tt/garden.py           Trồng cây và Lộ trình riêng
tt/tutor.py            Gia sư AI (trò chuyện và nói chuyện trực tiếp, phát âm, bài viết)
tt/exam.py             Thi thử TOCFL
tt/ai.py               gọi Gemini, giới hạn lượt dùng
tt/data.py             từ vựng, tách từ, câu hỏi, chấm phát âm theo thanh điệu
tt/i18n.py, i18n_more.py   chuỗi giao diện 5 ngôn ngữ
tt/legal.py            nội dung Điều khoản và Quyền riêng tư
tt/data/               từ vựng TOCFL/TBCL, CC-CEDICT, bài học, đề thi
supabase/              SQL tạo bảng và phân quyền
tools/                 công cụ dịch, dựng đề, tạo ảnh
tests/                 kiểm tra tự động
assets/                CSS, JS (giọng nói, ghi âm, đăng nhập, PWA), phông, icon, gấu, âm thanh đề
```

## Nguồn dữ liệu và giấy phép

Từ vựng theo danh sách TBCL/TOCFL, từ điển mở rộng CC-CEDICT (CC BY-SA 4.0), Unihan, bảng âm Hán Việt. Phông LXGW WenKai TC và Be Vietnam Pro (SIL OFL), icon Phosphor (MIT), supabase-js (MIT).
