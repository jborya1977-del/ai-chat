-- Supabase -> SQL Editor -> New query -> shu kodni bir marta ishga tushiring.

create table if not exists public.chats (
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  id text not null,
  title text,
  data jsonb not null default '[]',
  updated_at timestamptz not null default now(),
  primary key (user_id, id)
);

create table if not exists public.settings (
  user_id uuid primary key default auth.uid() references auth.users(id) on delete cascade,
  data jsonb not null default '{}',
  updated_at timestamptz not null default now()
);

alter table public.chats enable row level security;
alter table public.settings enable row level security;

drop policy if exists "own chats" on public.chats;
create policy "own chats" on public.chats for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "own settings" on public.settings;
create policy "own settings" on public.settings for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Rasm va fayllar uchun yopiq (private) bucket
insert into storage.buckets (id, name, public)
values ('files', 'files', false)
on conflict (id) do nothing;

drop policy if exists "own files read" on storage.objects;
create policy "own files read" on storage.objects for select
  using (bucket_id = 'files' and (storage.foldername(name))[1] = auth.uid()::text);

drop policy if exists "own files insert" on storage.objects;
create policy "own files insert" on storage.objects for insert
  with check (bucket_id = 'files' and (storage.foldername(name))[1] = auth.uid()::text);

drop policy if exists "own files update" on storage.objects;
create policy "own files update" on storage.objects for update
  using (bucket_id = 'files' and (storage.foldername(name))[1] = auth.uid()::text);

drop policy if exists "own files delete" on storage.objects;
create policy "own files delete" on storage.objects for delete
  using (bucket_id = 'files' and (storage.foldername(name))[1] = auth.uid()::text);

-- ===== Bilimlar bazasi (RAG) =====
create table if not exists public.kb (
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  id text not null,
  name text,
  data jsonb not null default '{}',
  updated_at timestamptz not null default now(),
  primary key (user_id, id)
);
alter table public.kb enable row level security;
drop policy if exists "own kb" on public.kb;
create policy "own kb" on public.kb for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- ===== Chatni havola orqali ulashish =====
create table if not exists public.shares (
  id text primary key default replace(gen_random_uuid()::text, '-', ''),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  title text,
  data jsonb not null,
  created_at timestamptz not null default now()
);
alter table public.shares enable row level security;
drop policy if exists "own shares" on public.shares;
create policy "own shares" on public.shares for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Havolani biladigan har kim faqat shu bitta suhbatni o'qiy oladi (jadvalni ko'ra olmaydi)
create or replace function public.get_share(p_id text)
returns table(title text, data jsonb)
language sql security definer set search_path = public as $$
  select s.title, s.data from public.shares s where s.id = p_id
$$;
grant execute on function public.get_share(text) to anon, authenticated;

-- ===== Jamoaviy hujjatlar =====
create table if not exists public.docs (
  id text primary key default replace(gen_random_uuid()::text, '-', ''),
  key text not null default replace(gen_random_uuid()::text, '-', ''),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  title text,
  state text,
  updated_at timestamptz not null default now()
);
alter table public.docs enable row level security;
drop policy if exists "own docs" on public.docs;
create policy "own docs" on public.docs for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Havola (id + maxfiy key) bilan kirgan hamkasblar akkauntsiz ham o'qiy va yoza oladi
create or replace function public.doc_get(p_id text, p_key text)
returns table(title text, state text)
language sql security definer set search_path = public as $$
  select d.title, d.state from public.docs d where d.id = p_id and d.key = p_key
$$;
create or replace function public.doc_put(p_id text, p_key text, p_state text)
returns void
language plpgsql security definer set search_path = public as $$
begin
  if length(p_state) > 2000000 then
    raise exception 'Hujjat hajmi limitdan oshdi (max 2MB)';
  end if;
  update public.docs set state = p_state, updated_at = now() where id = p_id and key = p_key;
end;
$$;
grant execute on function public.doc_get(text, text) to anon, authenticated;
grant execute on function public.doc_put(text, text, text) to anon, authenticated;

-- ===== Server rejimidagi rejalashtirilgan vazifalar (ixtiyoriy) =====
create table if not exists public.task_runs (
  user_id uuid not null references auth.users(id) on delete cascade,
  task_id text not null,
  day date not null,
  primary key (user_id, task_id, day)
);
alter table public.task_runs enable row level security;  -- siyosatsiz: faqat service role

-- Edge Function'ni joylagach (supabase/functions/run-tasks), har 15 daqiqada chaqirish uchun:
-- create extension if not exists pg_cron;
-- create extension if not exists pg_net;
-- select cron.schedule('run-tasks', '*/15 * * * *', $$
--   select net.http_post(
--     url := 'https://LOYIHA_ID.supabase.co/functions/v1/run-tasks',
--     headers := '{"Authorization": "Bearer SERVICE_ROLE_KEY"}'::jsonb
--   )
-- $$);

-- Foydalanuvchilarga jadvallar bilan ishlash ruxsati
grant usage on schema public to anon, authenticated;
grant select, insert, update, delete on public.chats, public.settings, public.kb, public.shares, public.docs to authenticated;
