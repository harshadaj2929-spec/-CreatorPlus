-- ============================================================================
-- CreatorPulse AI — Supabase Schema
-- ============================================================================
-- Run this entire file in the Supabase SQL Editor:
--   https://supabase.com → your project → SQL Editor → New query → paste → Run
--
-- This creates all 5 tables the backend expects:
--   1. brand_profiles   — user's brand voice settings
--   2. projects         — one row per agent pipeline run
--   3. content_items    — pipeline output stored per project
--   4. agent_runs       — audit log of each agent run
--   5. drafts           — saved drafts & calendar items
-- ============================================================================


-- Enable the uuid-ossp extension for gen_random_uuid()
create extension if not exists "uuid-ossp";


-- ----------------------------------------------------------------------------
-- 1. brand_profiles
-- ----------------------------------------------------------------------------
-- Stores each user's brand voice profile (tone, voice description, sample
-- posts, target audience, words to avoid). One row per user_id.
create table if not exists brand_profiles (
    id                  uuid primary key default gen_random_uuid(),
    user_id             uuid not null unique,
    brand_name          text default '',
    tone                text default '',
    voice_description   text default '',
    sample_posts        jsonb default '[]'::jsonb,
    target_audience     text default '',
    avoid_words         jsonb default '[]'::jsonb,
    created_at          timestamptz default now(),
    updated_at          timestamptz default now()
);

-- Index for fast lookup by user_id
create index if not exists idx_brand_profiles_user_id on brand_profiles(user_id);


-- ----------------------------------------------------------------------------
-- 2. projects
-- ----------------------------------------------------------------------------
-- One row per content project / agent pipeline run.
create table if not exists projects (
    id                  uuid primary key default gen_random_uuid(),
    user_id             uuid not null,
    title               text not null default '',
    niche               text default '',
    platform            text default 'youtube',
    status              text default 'running',   -- running | done | failed
    created_at          timestamptz default now(),
    updated_at          timestamptz default now()
);

create index if not exists idx_projects_user_id on projects(user_id);
create index if not exists idx_projects_status on projects(status);


-- ----------------------------------------------------------------------------
-- 3. content_items
-- ----------------------------------------------------------------------------
-- Stores the full pipeline output (research, strategy, writer, critic, etc.)
-- as a JSON blob linked to a project.
create table if not exists content_items (
    id                  uuid primary key default gen_random_uuid(),
    project_id          uuid not null references projects(id) on delete cascade,
    type                text default 'pipeline_output',
    body                jsonb default '{}'::jsonb,
    created_at          timestamptz default now()
);

create index if not exists idx_content_items_project_id on content_items(project_id);


-- ----------------------------------------------------------------------------
-- 4. agent_runs
-- ----------------------------------------------------------------------------
-- Audit log of each agent pipeline execution.
create table if not exists agent_runs (
    id                  uuid primary key default gen_random_uuid(),
    project_id          uuid references projects(id) on delete set null,
    user_id             uuid not null,
    llm_provider        text default 'mock',       -- groq | gemini | mock
    status              text default 'running',   -- running | done | failed
    output              jsonb default '{}'::jsonb,
    tokens_used         integer default 0,
    created_at          timestamptz default now(),
    completed_at        timestamptz
);

create index if not exists idx_agent_runs_project_id on agent_runs(project_id);
create index if not exists idx_agent_runs_user_id on agent_runs(user_id);


-- ----------------------------------------------------------------------------
-- 5. drafts
-- ----------------------------------------------------------------------------
-- Saved drafts and scheduled calendar items (from Toolkit, Planner, Agent Studio).
create table if not exists drafts (
    id                  uuid primary key default gen_random_uuid(),
    platform            text default 'youtube',
    title               text not null default '',
    status              text default 'idea',      -- idea | drafted | scheduled | published
    scheduled_date      date,
    tags                jsonb default '[]'::jsonb,
    language            text default 'English',
    hook                text,
    content_payload     jsonb default '{}'::jsonb,
    created_at          timestamptz default now(),
    updated_at          timestamptz default now()
);

create index if not exists idx_drafts_platform on drafts(platform);
create index if not exists idx_drafts_status on drafts(status);
create index if not exists idx_drafts_scheduled_date on drafts(scheduled_date);


-- ----------------------------------------------------------------------------
-- Row Level Security (RLS)
-- ----------------------------------------------------------------------------
-- For a prototype/demo, we disable RLS so the backend (using the service-role
-- key, which bypasses RLS) can read/write freely. In production, you would
-- enable RLS and add policies per user_id.
--
alter table brand_profiles  disable row level security;
alter table projects        disable row level security;
alter table content_items   disable row level security;
alter table agent_runs      disable row level security;
alter table drafts          disable row level security;


-- ============================================================================
-- Done! Verify with:
--   select table_name from information_schema.tables
--   where table_schema = 'public' order by table_name;
-- ============================================================================
