-- 天天華語 (bản Python) · bảng lưu tiến độ và hàm xóa tài khoản.
-- Chạy một lần trong Supabase → SQL Editor → New query → dán toàn bộ → Run.

create table if not exists public.progress (
  user_id    uuid primary key references auth.users (id) on delete cascade,
  data       jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

alter table public.progress enable row level security;

drop policy if exists "progress: read own"   on public.progress;
drop policy if exists "progress: insert own" on public.progress;
drop policy if exists "progress: update own" on public.progress;
drop policy if exists "progress: delete own" on public.progress;

create policy "progress: read own"   on public.progress for select using (auth.uid() = user_id);
create policy "progress: insert own" on public.progress for insert with check (auth.uid() = user_id);
create policy "progress: update own" on public.progress for update using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "progress: delete own" on public.progress for delete using (auth.uid() = user_id);

-- Giới hạn kích thước để tránh lạm dụng (khoảng 2 MB mỗi người)
alter table public.progress drop constraint if exists progress_size;
alter table public.progress add constraint progress_size check (pg_column_size(data) < 2000000);

-- Người dùng tự xóa tài khoản của mình (và dữ liệu, nhờ on delete cascade)
create or replace function public.delete_me()
returns void
language plpgsql
security definer
set search_path = public, auth
as $$
begin
  if auth.uid() is null then
    raise exception 'not signed in';
  end if;
  delete from auth.users where id = auth.uid();
end;
$$;

revoke all on function public.delete_me() from public, anon;
grant execute on function public.delete_me() to authenticated;

-- Dữ liệu người dùng tự nguyện góp để cải thiện AI (bật ở trang Tài khoản, mặc định tắt).
-- kind = 'hw'   : chữ viết tay (ảnh 32x32 đã chuẩn hóa, dạng PNG base64) + chữ người dùng xác nhận là đúng
-- kind = 'pron' : kết quả luyện phát âm (câu mẫu, câu máy nghe được, điểm từng chữ). Không lưu file ghi âm.
create table if not exists public.contrib (
  id         bigserial primary key,
  user_id    uuid not null references auth.users (id) on delete cascade,
  kind       text not null check (kind in ('hw', 'pron')),
  label      text not null default '',
  payload    jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
alter table public.contrib enable row level security;
drop policy if exists "contrib: insert own" on public.contrib;
drop policy if exists "contrib: read own"   on public.contrib;
drop policy if exists "contrib: delete own" on public.contrib;
create policy "contrib: insert own" on public.contrib for insert with check (auth.uid() = user_id);
create policy "contrib: read own"   on public.contrib for select using (auth.uid() = user_id);
create policy "contrib: delete own" on public.contrib for delete using (auth.uid() = user_id);
alter table public.contrib drop constraint if exists contrib_size;
alter table public.contrib add constraint contrib_size check (pg_column_size(payload) < 20000);
create index if not exists contrib_kind_idx on public.contrib (kind, created_at);
