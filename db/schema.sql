-- 自研短剧流水线 · SQLite schema (Phase 1 + Phase 2 幂等兼容)
CREATE TABLE IF NOT EXISTS projects (
  id TEXT PRIMARY KEY, name TEXT, style TEXT,
  resolution TEXT DEFAULT '1080P', aspect TEXT DEFAULT '16:9',
  pacing_mode TEXT DEFAULT 'fast_hook', video_engine TEXT DEFAULT 'r2v_lms_1080p',
  skill_id TEXT DEFAULT 'native-default',
  input_modality TEXT DEFAULT 'narrative',
  proportion_lock TEXT DEFAULT '',
  world_charter TEXT DEFAULT '',
  paratext_notes TEXT DEFAULT '',
  story_bible TEXT DEFAULT '',
  status TEXT DEFAULT 'idle', created_at INTEGER, updated_at INTEGER
);
CREATE TABLE IF NOT EXISTS chapters (
  id TEXT PRIMARY KEY, project_id TEXT, title TEXT, seq INTEGER,
  novel TEXT, word_count INTEGER DEFAULT 0,
  script TEXT, outline TEXT, blocking_map TEXT DEFAULT '',
  final_path TEXT, subtitled_path TEXT, srt_path TEXT,
  status TEXT DEFAULT 'pending'
);
CREATE TABLE IF NOT EXISTS assets (
  id TEXT PRIMARY KEY, project_id TEXT, category TEXT, name TEXT,
  description TEXT, prompt TEXT, prompt_used TEXT DEFAULT '',
  image_path TEXT, audio_path TEXT,
  voice_desc TEXT DEFAULT '', voice_desc_used TEXT DEFAULT '',
  locked INTEGER DEFAULT 0,
  source TEXT DEFAULT 'ai', parent_asset_id TEXT,
  variant_type TEXT DEFAULT '', variant_label TEXT DEFAULT '',
  scope_start INTEGER, scope_end INTEGER,
  seed INTEGER, status TEXT DEFAULT 'pending', error TEXT
);
CREATE TABLE IF NOT EXISTS shots (
  id TEXT PRIMARY KEY, project_id TEXT, chapter_id TEXT, idx INTEGER,
  scene TEXT, camera TEXT, visual TEXT, dialogue TEXT,
  scene_emotion_code TEXT DEFAULT '',
  refs TEXT,
  prompt TEXT, prompt_used TEXT DEFAULT '',
  seed INTEGER, duration REAL, real_duration REAL,
  status TEXT DEFAULT 'pending',
  video_path TEXT, error TEXT, attempts INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_shots_proj ON shots(project_id, chapter_id, idx);

-- 二期扩展：异步串行任务队列（防重复排队、GPU 并发保护）
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL,
  job_type TEXT NOT NULL,
  target_id TEXT DEFAULT '',
  params TEXT DEFAULT '{}',
  status TEXT DEFAULT 'pending',
  priority INTEGER DEFAULT 10,
  progress_msg TEXT DEFAULT '',
  attempts INTEGER DEFAULT 0,
  error TEXT,
  created_at INTEGER,
  started_at INTEGER,
  finished_at INTEGER
);
CREATE INDEX IF NOT EXISTS ix_jobs_status ON jobs(status, priority DESC, created_at ASC);

-- 二期扩展：单镜重生成审计与旧版快照回滚表
CREATE TABLE IF NOT EXISTS shot_history (
  id TEXT PRIMARY KEY,
  shot_id TEXT NOT NULL,
  project_id TEXT NOT NULL,
  attempt INTEGER,
  reason TEXT,
  seed_before INTEGER,
  seed_after INTEGER,
  prompt_snapshot TEXT,
  video_path_snapshot TEXT,
  result TEXT,
  created_at INTEGER
);
CREATE INDEX IF NOT EXISTS ix_shot_hist ON shot_history(shot_id, created_at DESC);
