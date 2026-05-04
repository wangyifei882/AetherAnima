-- AI 动漫短剧自动化生成系统 — MySQL DDL
-- 使用方法: mysql -u root -p < data/aidongman.ddl

CREATE DATABASE IF NOT EXISTS aidongman
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE aidongman;

-- 项目表
CREATE TABLE IF NOT EXISTS projects (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(255) NOT NULL,
    raw_script TEXT,
    status VARCHAR(32) DEFAULT 'draft',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 角色表
CREATE TABLE IF NOT EXISTS characters (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    project_id BIGINT NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    prompt TEXT,
    role_type VARCHAR(32),
    card_image_path VARCHAR(512),
    voice_id VARCHAR(128),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 分镜表
CREATE TABLE IF NOT EXISTS shots (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    project_id BIGINT NOT NULL,
    shot_index INT NOT NULL,
    scene_description TEXT,
    characters_json JSON,
    prompt_json JSON,
    status VARCHAR(32) DEFAULT 'pending',
    video_path VARCHAR(512),
    audio_path VARCHAR(512),
    tail_frame_path VARCHAR(512),
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 音效表
CREATE TABLE IF NOT EXISTS shot_sound_effects (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    shot_id BIGINT NOT NULL,
    file_path VARCHAR(512) NOT NULL,
    time_offset DECIMAL(10,3) NOT NULL,
    FOREIGN KEY (shot_id) REFERENCES shots(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- API 调用日志表
CREATE TABLE IF NOT EXISTS api_call_log (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    project_id BIGINT NOT NULL,
    tool_name VARCHAR(64) NOT NULL,
    shot_index INT,
    input_summary TEXT,
    success TINYINT,
    error_message TEXT,
    duration_ms INT,
    retry_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- LangGraph Checkpoint 表（兼容 LangGraph SqliteSaver 格式）
CREATE TABLE IF NOT EXISTS checkpoints (
    thread_id VARCHAR(255) NOT NULL,
    checkpoint_ns VARCHAR(255) NOT NULL DEFAULT '',
    checkpoint_id VARCHAR(255) NOT NULL,
    parent_checkpoint_id VARCHAR(255),
    checkpoint LONGBLOB NOT NULL,
    metadata LONGBLOB,
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 索引
CREATE INDEX idx_characters_project ON characters(project_id, name);
CREATE INDEX idx_shots_project ON shots(project_id, shot_index);
CREATE INDEX idx_api_log_project ON api_call_log(project_id, created_at);
