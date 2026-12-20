-- AI Resume-Job Description Matcher
-- MySQL 8.0+ Database Schema

CREATE DATABASE IF NOT EXISTS resume_matcher_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE resume_matcher_db;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(180) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS analyses (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  job_title VARCHAR(180) NOT NULL,
  company_name VARCHAR(180) NOT NULL,
  similarity_score FLOAT NOT NULL,
  skill_match_rate FLOAT NOT NULL DEFAULT 0.0,
  matching_skills JSON NOT NULL,
  missing_skills JSON NOT NULL,
  additional_skills JSON NOT NULL,
  resume_filename VARCHAR(255) NULL,
  extraction_status VARCHAR(40) NOT NULL DEFAULT 'success',
  resume_word_count INT NOT NULL DEFAULT 0,
  jd_word_count INT NOT NULL DEFAULT 0,
  page_count INT NOT NULL DEFAULT 1,
  top_matching_terms JSON NOT NULL,
  top_missing_terms JSON NOT NULL,
  recommendations JSON NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_analyses_user_id (user_id),
  INDEX idx_analyses_created_at (created_at),
  CONSTRAINT fk_analyses_user
    FOREIGN KEY (user_id) REFERENCES users (id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
