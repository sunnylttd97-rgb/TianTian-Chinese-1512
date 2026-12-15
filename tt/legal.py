"""Điều khoản sử dụng và chính sách quyền riêng tư (HTML tĩnh, tiếng Việt và tiếng Anh).

Các ngôn ngữ khác hiển thị bản tiếng Anh. Email liên hệ lấy từ biến môi trường TT_CONTACT.
"""

from __future__ import annotations

import html
import os

_C = html.escape(os.getenv("TT_CONTACT", "") or "")
_CV = f'<a href="mailto:{_C}">{_C}</a>' if _C else "trang Facebook của 天天華語"
_CE = f'<a href="mailto:{_C}">{_C}</a>' if _C else "the 天天華語 Facebook page"
_UPD = "14/12/2026"

PRIVACY_VI = f"""
<h1>Chính sách quyền riêng tư</h1>
<p class="muted">Cập nhật {_UPD}</p>
<p>天天華語 (Tiantian Chinese) là ứng dụng học tiếng Hoa phồn thể. Trang này giải thích app thu thập những gì, dùng để làm gì và bạn kiểm soát dữ liệu của mình ra sao.</p>
<h2>Khi bạn không đăng nhập</h2>
<p>Tiến độ học (bài đã học, khu vườn Trồng cây, kết quả xếp lớp, ngôn ngữ giao diện) chỉ được lưu trong trình duyệt trên máy của bạn. Chúng tôi không nhận được dữ liệu này.</p>
<h2>Khi bạn đăng nhập</h2>
<ul>
<li>Chúng tôi lưu email, tên hiển thị và ảnh đại diện mà Google cung cấp (nếu bạn đăng nhập bằng Google), cùng tiến độ học của bạn, để đồng bộ giữa các thiết bị.</li>
<li>Dữ liệu được lưu trên Supabase (máy chủ đặt tại Tokyo, Nhật Bản), có phân quyền để chỉ bạn đọc và sửa được dữ liệu của mình.</li>
<li>Chúng tôi không dùng mật khẩu. Đăng nhập bằng email là qua liên kết gửi vào hộp thư của bạn.</li>
</ul>
<h2>Tính năng AI</h2>
<ul>
<li>Khi bạn dùng Gia sư AI, dịch đoạn văn, chấm bài viết, đọc ảnh hoặc nhận xét phát âm, nội dung bạn gửi (chữ, câu máy nghe được, ảnh chụp) được chuyển tới Google Gemini API để tạo câu trả lời. Không gửi kèm tên hay email của bạn.</li>
<li>Nhận dạng giọng nói do trình duyệt thực hiện (Chrome và Edge gửi âm thanh tới dịch vụ nhận dạng của Google hoặc Microsoft). Bản ghi âm để bạn nghe lại chỉ nằm trên máy bạn và mất khi tải lại trang.</li>
<li>Câu trả lời của AI có thể sai. Hãy kiểm tra lại với giáo viên hoặc tài liệu chính thức.</li>
</ul>
<h2>Góp dữ liệu để cải thiện AI (tự nguyện)</h2>
<p>Mục này mặc định tắt. Nếu bạn bật ở trang Tài khoản, app lưu chữ bạn viết tay (ảnh nhỏ 32×32 điểm ảnh) kèm chữ bạn xác nhận là đúng, và kết quả luyện phát âm (câu mẫu, câu máy nghe được, điểm từng chữ). Không lưu file ghi âm, không kèm tên hay email. Chúng tôi chỉ dùng dữ liệu này để huấn luyện lại mô hình nhận dạng chữ viết tay và chấm phát âm của app. Bạn có thể tắt bất cứ lúc nào; xóa tài khoản sẽ xóa luôn mọi dữ liệu đã góp.</p>
<h2>Những gì chúng tôi không làm</h2>
<p>Không quảng cáo, không bán hay chia sẻ dữ liệu cá nhân cho bên thứ ba, không dùng cookie theo dõi.</p>
<h2>Quyền của bạn</h2>
<ul>
<li>Xem và đồng bộ dữ liệu ở trang Tài khoản.</li>
<li>Xóa vĩnh viễn tài khoản và toàn bộ dữ liệu trên máy chủ bằng nút "Xóa tài khoản" ở trang Tài khoản. Việc xóa có hiệu lực ngay.</li>
<li>Xóa tiến độ trên máy bằng nút "Bắt đầu lại trên máy này".</li>
</ul>
<h2>Trẻ em</h2>
<p>Người dưới 13 tuổi cần có sự đồng ý của cha mẹ hoặc người giám hộ trước khi tạo tài khoản.</p>
<h2>Liên hệ</h2>
<p>Mọi câu hỏi về quyền riêng tư, vui lòng liên hệ qua {_CV}.</p>
"""

PRIVACY_EN = f"""
<h1>Privacy policy</h1>
<p class="muted">Updated {_UPD}</p>
<p>天天華語 (Tiantian Chinese) is an app for learning Traditional Chinese. This page explains what the app collects, why, and how you stay in control.</p>
<h2>If you don't sign in</h2>
<p>Your progress (finished lessons, your Plant-a-tree garden, placement result, interface language) is stored only in your browser on your device. We never receive it.</p>
<h2>If you sign in</h2>
<ul>
<li>We store your email, display name and profile picture from Google (if you use Google sign-in) and your learning progress, so it syncs across devices.</li>
<li>Data is stored with Supabase (servers in Tokyo, Japan) with row-level security, so only you can read or change your data.</li>
<li>We never use passwords. Email sign-in works through a link sent to your inbox.</li>
</ul>
<h2>AI features</h2>
<ul>
<li>When you use the AI tutor, paragraph translation, writing feedback, photo reading or pronunciation feedback, what you submit (text, what speech recognition heard, photos) is sent to the Google Gemini API to produce a reply. Your name and email are not sent.</li>
<li>Speech recognition is done by your browser (Chrome and Edge send audio to Google's or Microsoft's recognition service). Recordings you can play back stay on your device and are gone when you reload.</li>
<li>AI answers can be wrong. Please check with a teacher or official materials.</li>
</ul>
<h2>Contributing data to improve the AI (optional)</h2>
<p>This is off by default. If you turn it on in your Account, the app saves your handwritten characters (small 32×32-pixel images) with the character you confirmed, and your pronunciation results (target sentence, what was heard, per-character score). No audio recordings, no name or email. We use this data only to retrain the app's handwriting recognition and pronunciation models. You can turn it off at any time; deleting your account deletes all your contributions.</p>
<h2>What we don't do</h2>
<p>No ads, no selling or sharing of personal data with third parties, no tracking cookies.</p>
<h2>Your rights</h2>
<ul>
<li>See and sync your data on the Account page.</li>
<li>Permanently delete your account and all server data with "Delete account" on the Account page. Deletion is immediate.</li>
<li>Clear progress on a device with "Start over on this device".</li>
</ul>
<h2>Children</h2>
<p>Users under 13 need permission from a parent or guardian before creating an account.</p>
<h2>Contact</h2>
<p>For any privacy question, contact us via {_CE}.</p>
"""

TERMS_VI = f"""
<h1>Điều khoản sử dụng</h1>
<p class="muted">Cập nhật {_UPD}</p>
<h2>Dịch vụ</h2>
<p>天天華語 cung cấp bài học, từ điển, thử thách Trồng cây, gia sư AI và đề thi thử để bạn tự học tiếng Hoa phồn thể. Ứng dụng miễn phí và được cung cấp "nguyên trạng", có thể thay đổi hoặc tạm ngừng mà không báo trước.</p>
<h2>Sử dụng hợp lý</h2>
<ul>
<li>Tính năng AI có giới hạn số lượt mỗi ngày cho mỗi người để mọi người cùng dùng được.</li>
<li>Không dùng app để gửi nội dung vi phạm pháp luật, quấy rối, hoặc cố tình làm quá tải hệ thống.</li>
</ul>
<h2>Nội dung và bản quyền</h2>
<ul>
<li>Danh sách từ vựng dựa trên khung TBCL và từ điển mở CC-CEDICT (giấy phép CC BY-SA 4.0).</li>
<li>Đề thi mẫu và file nghe trong phần Thi thử thuộc bản quyền của 國家華語測驗推動工作委員會 (SC-TOP). Chúng được đưa vào chỉ để luyện thi, không thu phí. Nếu bên giữ bản quyền yêu cầu, chúng tôi sẽ gỡ ngay.</li>
<li>Đề do AI soạn và câu trả lời của AI chỉ mang tính tham khảo, không phải đề thi hay đáp án chính thức.</li>
</ul>
<h2>Trách nhiệm</h2>
<p>Chúng tôi cố gắng giữ nội dung chính xác nhưng không bảo đảm kết quả thi. Bạn tự chịu trách nhiệm về việc sử dụng thông tin trong app.</p>
<h2>Tài khoản</h2>
<p>Bạn có thể xóa tài khoản bất cứ lúc nào ở trang Tài khoản. Xem thêm ở Chính sách quyền riêng tư.</p>
<h2>Liên hệ</h2>
<p>Góp ý hoặc báo lỗi qua {_CV}.</p>
"""

TERMS_EN = f"""
<h1>Terms of use</h1>
<p class="muted">Updated {_UPD}</p>
<h2>The service</h2>
<p>天天華語 offers lessons, a dictionary, the Plant-a-tree challenge, an AI tutor and mock tests for self-study of Traditional Chinese. It is free and provided "as is", and may change or pause without notice.</p>
<h2>Fair use</h2>
<ul>
<li>AI features have a daily limit per person so everyone can use them.</li>
<li>Don't use the app to send unlawful or abusive content or to deliberately overload it.</li>
</ul>
<h2>Content and copyright</h2>
<ul>
<li>Vocabulary is based on the TBCL framework and the open CC-CEDICT dictionary (CC BY-SA 4.0).</li>
<li>Sample papers and audio in Mock test are copyright of 國家華語測驗推動工作委員會 (SC-TOP). They are included free of charge for test practice only and will be removed promptly at the rights holder's request.</li>
<li>AI-written papers and AI answers are for reference only, not official tests or answer keys.</li>
</ul>
<h2>Liability</h2>
<p>We try to keep content accurate but don't guarantee test results. You are responsible for how you use information from the app.</p>
<h2>Accounts</h2>
<p>You can delete your account at any time on the Account page. See the Privacy policy for details.</p>
<h2>Contact</h2>
<p>Feedback or bug reports via {_CE}.</p>
"""

LEGAL = {"privacy": {"vi": PRIVACY_VI, "en": PRIVACY_EN}, "terms": {"vi": TERMS_VI, "en": TERMS_EN}}
