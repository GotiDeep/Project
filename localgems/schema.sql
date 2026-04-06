-- =============================================================================
--  LocalGems Platform — PostgreSQL Database Schema
--  Version : 1.0  |  Date: 2026-03-23
--  All 15 tables from Data Dictionary + Avatar, Role Switch, OTP, Category Requests
-- =============================================================================

-- Run once: CREATE DATABASE localgems ENCODING 'UTF8';
-- Then: \c localgems

-- ─── ENUMS ───────────────────────────────────────────────────────────────────

CREATE TYPE user_role            AS ENUM ('Admin', 'Talent', 'User');
CREATE TYPE active_role_type     AS ENUM ('Talentor', 'Client');
CREATE TYPE expertise_level      AS ENUM ('Beginner', 'Intermediate', 'Advanced', 'Expert');
CREATE TYPE media_type_enum      AS ENUM ('Image', 'Video', 'Audio');
CREATE TYPE booking_status_enum  AS ENUM ('Pending', 'Confirmed', 'Completed', 'Cancelled');
CREATE TYPE payment_status_enum  AS ENUM ('Pending', 'Success', 'Failed', 'Refunded');
CREATE TYPE event_status_enum    AS ENUM ('Open', 'In Progress', 'Closed');
CREATE TYPE notif_type_enum      AS ENUM ('Booking', 'Message', 'Review', 'Payment', 'System', 'Spotlight');
CREATE TYPE report_reason_enum   AS ENUM ('Fake Profile', 'Inappropriate Content', 'Spam', 'Harassment', 'Other');
CREATE TYPE report_status_enum   AS ENUM ('Pending', 'Under Review', 'Resolved', 'Dismissed');
CREATE TYPE promo_type_enum      AS ENUM ('Featured', 'Spotlight', 'Top of Search');
CREATE TYPE spotlight_req_enum   AS ENUM ('Pending', 'Approved', 'Rejected', 'Payment Pending', 'Active');
CREATE TYPE category_req_enum    AS ENUM ('Pending', 'Approved', 'Rejected');
CREATE TYPE otp_purpose_enum     AS ENUM ('Email Verification', 'Phone Verification', 'Password Reset', 'Login');
CREATE TYPE admin_action_enum    AS ENUM (
    'User Banned', 'Profile Approved', 'Profile Rejected',
    'Report Resolved', 'Category Added', 'Category Approved',
    'Category Rejected', 'Spotlight Approved', 'Spotlight Rejected',
    'Payment Verified', 'Other'
);


-- ─── TABLE 01: USERS ─────────────────────────────────────────────────────────
-- Core user table. One account can be both Talentor + Client (dual role).
-- Custom auth: login via email OR phone. No Django default auth.
-- Avatar system: avatar_id 1-6 instead of uploaded profile pictures.

CREATE TABLE users (
    user_id         SERIAL          PRIMARY KEY,
    name            VARCHAR(100)    NOT NULL,
    email           VARCHAR(150)    UNIQUE,                          -- nullable: phone can be used instead
    phone           VARCHAR(20)     UNIQUE,                          -- nullable: email can be used instead
    password        VARCHAR(255)    NOT NULL,                        -- argon2/bcrypt hash
    role            user_role       NOT NULL DEFAULT 'User',

    -- Dual role system
    is_talentor     BOOLEAN         NOT NULL DEFAULT FALSE,
    is_client       BOOLEAN         NOT NULL DEFAULT TRUE,
    active_role     active_role_type NOT NULL DEFAULT 'Client',      -- navbar switch state

    -- Location for nearby search
    city            VARCHAR(100),
    state           VARCHAR(100),
    country         VARCHAR(100),
    latitude        DECIMAL(10,7),
    longitude       DECIMAL(10,7),

    -- Avatar (1–6 built-in avatars, no file upload)
    avatar_id       SMALLINT        NOT NULL DEFAULT 1 CHECK (avatar_id BETWEEN 1 AND 6),

    is_verified     BOOLEAN         NOT NULL DEFAULT FALSE,
    is_active       BOOLEAN         NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_users_contact CHECK (email IS NOT NULL OR phone IS NOT NULL)
);

CREATE INDEX idx_users_location ON users (latitude, longitude);
CREATE INDEX idx_users_role     ON users (role);


-- ─── TABLE 02: TALENT CATEGORIES ─────────────────────────────────────────────
-- Admin-managed. Talent can request new categories (see category_requests table).

CREATE TABLE talent_categories (
    category_id     SERIAL          PRIMARY KEY,
    category_name   VARCHAR(100)    NOT NULL UNIQUE,
    description     TEXT,
    icon_url        VARCHAR(255),
    is_active       BOOLEAN         NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);


-- ─── TABLE 03: TALENT PROFILES ───────────────────────────────────────────────

CREATE TABLE talent_profiles (
    talent_id           SERIAL          PRIMARY KEY,
    user_id             INT             NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    bio                 TEXT,
    experience_years    INT             DEFAULT 0,
    experience_details  TEXT,
    availability        VARCHAR(255),
    hourly_rate         DECIMAL(10,2)   DEFAULT 0.00,
    is_available        BOOLEAN         NOT NULL DEFAULT TRUE,
    avg_rating          FLOAT           DEFAULT 0.0,
    total_bookings      INT             DEFAULT 0,
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),

    UNIQUE (user_id)    -- one talent profile per user
);

CREATE INDEX idx_talent_rating    ON talent_profiles (avg_rating DESC);
CREATE INDEX idx_talent_available ON talent_profiles (is_available);


-- ─── TABLE 04: TALENT SKILLS ─────────────────────────────────────────────────
-- One talent can have multiple skills across multiple categories.

CREATE TABLE talent_skills (
    skill_id        SERIAL          PRIMARY KEY,
    talent_id       INT             NOT NULL REFERENCES talent_profiles(talent_id) ON DELETE CASCADE,
    category_id     INT             NOT NULL REFERENCES talent_categories(category_id),
    expertise_level expertise_level NOT NULL DEFAULT 'Beginner',
    description     TEXT,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),

    UNIQUE (talent_id, category_id)  -- no duplicate skill per category
);


-- ─── TABLE 05: PORTFOLIO MEDIA ───────────────────────────────────────────────

CREATE TABLE portfolio_media (
    media_id        SERIAL          PRIMARY KEY,
    talent_id       INT             NOT NULL REFERENCES talent_profiles(talent_id) ON DELETE CASCADE,
    media_type      media_type_enum NOT NULL,
    media_url       VARCHAR(255)    NOT NULL,
    thumbnail_url   VARCHAR(255),
    title           VARCHAR(150),
    description     TEXT,
    is_featured     BOOLEAN         NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_media_talent ON portfolio_media (talent_id);


-- ─── TABLE 06: BOOKINGS ──────────────────────────────────────────────────────

CREATE TABLE bookings (
    booking_id          SERIAL              PRIMARY KEY,
    user_id             INT                 NOT NULL REFERENCES users(user_id),
    talent_id           INT                 NOT NULL REFERENCES talent_profiles(talent_id),
    skill_id            INT                 REFERENCES talent_skills(skill_id),
    event_date          TIMESTAMPTZ         NOT NULL,
    duration_hours      DECIMAL(4,2)        NOT NULL DEFAULT 1.00,
    location_details    TEXT,
    notes               TEXT,
    status              booking_status_enum NOT NULL DEFAULT 'Pending',
    total_amount        DECIMAL(10,2)       NOT NULL DEFAULT 0.00,
    created_at          TIMESTAMPTZ         NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ         NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_bookings_user   ON bookings (user_id);
CREATE INDEX idx_bookings_talent ON bookings (talent_id);
CREATE INDEX idx_bookings_status ON bookings (status);
CREATE INDEX idx_bookings_date   ON bookings (event_date);


-- ─── TABLE 07: PAYMENTS ──────────────────────────────────────────────────────

CREATE TABLE payments (
    payment_id      SERIAL              PRIMARY KEY,
    booking_id      INT                 REFERENCES bookings(booking_id),
    user_id         INT                 NOT NULL REFERENCES users(user_id),
    amount          DECIMAL(10,2)       NOT NULL,
    currency        VARCHAR(10)         NOT NULL DEFAULT 'INR',
    payment_method  VARCHAR(50),
    transaction_id  VARCHAR(255)        UNIQUE,
    gateway         VARCHAR(50),        -- Razorpay, Stripe, etc.
    status          payment_status_enum NOT NULL DEFAULT 'Pending',
    paid_at         TIMESTAMPTZ,
    created_at      TIMESTAMPTZ         NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_payments_booking ON payments (booking_id);
CREATE INDEX idx_payments_user    ON payments (user_id);
CREATE INDEX idx_payments_status  ON payments (status);


-- ─── TABLE 08: RATINGS & REVIEWS ─────────────────────────────────────────────

CREATE TABLE ratings_reviews (
    review_id       SERIAL          PRIMARY KEY,
    booking_id      INT             NOT NULL REFERENCES bookings(booking_id),
    user_id         INT             NOT NULL REFERENCES users(user_id),
    talent_id       INT             NOT NULL REFERENCES talent_profiles(talent_id),
    rating          DECIMAL(2,1)    NOT NULL CHECK (rating >= 1.0 AND rating <= 5.0),
    review_text     TEXT,
    is_verified     BOOLEAN         NOT NULL DEFAULT FALSE,   -- verified = from completed booking
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),

    UNIQUE (booking_id, user_id)    -- one review per booking per user
);

CREATE INDEX idx_reviews_talent ON ratings_reviews (talent_id);


-- ─── TABLE 09: EVENT REQUESTS ────────────────────────────────────────────────
-- Event organizers post public talent requirements; talent can browse and apply.

CREATE TABLE event_requests (
    event_id            SERIAL              PRIMARY KEY,
    user_id             INT                 NOT NULL REFERENCES users(user_id),
    category_id         INT                 REFERENCES talent_categories(category_id),
    title               VARCHAR(200)        NOT NULL,
    description         TEXT,
    event_date          TIMESTAMPTZ         NOT NULL,
    location            VARCHAR(255),
    budget_min          DECIMAL(10,2)       DEFAULT 0.00,
    budget_max          DECIMAL(10,2)       DEFAULT 0.00,
    expertise_required  expertise_level     DEFAULT 'Beginner',
    status              event_status_enum   NOT NULL DEFAULT 'Open',
    created_at          TIMESTAMPTZ         NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ         NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_events_status   ON event_requests (status);
CREATE INDEX idx_events_category ON event_requests (category_id);


-- ─── TABLE 10: MESSAGES ──────────────────────────────────────────────────────

CREATE TABLE messages (
    message_id      SERIAL      PRIMARY KEY,
    sender_id       INT         NOT NULL REFERENCES users(user_id),
    receiver_id     INT         NOT NULL REFERENCES users(user_id),
    booking_id      INT         REFERENCES bookings(booking_id),   -- nullable
    message_text    TEXT        NOT NULL,
    is_read         BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_no_self_message CHECK (sender_id <> receiver_id)
);

CREATE INDEX idx_messages_sender   ON messages (sender_id);
CREATE INDEX idx_messages_receiver ON messages (receiver_id);
CREATE INDEX idx_messages_unread   ON messages (receiver_id) WHERE is_read = FALSE;


-- ─── TABLE 11: NOTIFICATIONS ─────────────────────────────────────────────────

CREATE TABLE notifications (
    notification_id SERIAL              PRIMARY KEY,
    user_id         INT                 NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    type            notif_type_enum     NOT NULL,
    title           VARCHAR(150)        NOT NULL,
    body            TEXT,
    reference_id    INT,                -- ID of related record
    reference_type  VARCHAR(50),        -- 'Booking', 'Message', etc.
    is_read         BOOLEAN             NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ         NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_notif_user   ON notifications (user_id);
CREATE INDEX idx_notif_unread ON notifications (user_id) WHERE is_read = FALSE;


-- ─── TABLE 12: SAVED / FAVORITES ─────────────────────────────────────────────

CREATE TABLE saved_favorites (
    saved_id    SERIAL      PRIMARY KEY,
    user_id     INT         NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    talent_id   INT         NOT NULL REFERENCES talent_profiles(talent_id) ON DELETE CASCADE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (user_id, talent_id)
);


-- ─── TABLE 13: REPORTS / FLAGS ───────────────────────────────────────────────

CREATE TABLE reports_flags (
    report_id           SERIAL              PRIMARY KEY,
    reported_by         INT                 NOT NULL REFERENCES users(user_id),
    reported_user_id    INT                 REFERENCES users(user_id),       -- nullable
    reported_talent_id  INT                 REFERENCES talent_profiles(talent_id), -- nullable
    reason              report_reason_enum  NOT NULL,
    description         TEXT,
    status              report_status_enum  NOT NULL DEFAULT 'Pending',
    admin_notes         TEXT,
    created_at          TIMESTAMPTZ         NOT NULL DEFAULT NOW(),
    resolved_at         TIMESTAMPTZ,

    CONSTRAINT chk_report_target CHECK (
        reported_user_id IS NOT NULL OR reported_talent_id IS NOT NULL
    )
);

CREATE INDEX idx_reports_status ON reports_flags (status);


-- ─── TABLE 14: PROMO / SPOTLIGHT ─────────────────────────────────────────────
-- Only 6 spotlight slots per week. Fee fixed at ₹2000.

CREATE TABLE promo_spotlight (
    promo_id        SERIAL          PRIMARY KEY,
    talent_id       INT             NOT NULL REFERENCES talent_profiles(talent_id),
    promo_type      promo_type_enum NOT NULL DEFAULT 'Spotlight',
    start_date      TIMESTAMPTZ     NOT NULL,
    end_date        TIMESTAMPTZ     NOT NULL,
    amount_paid     DECIMAL(10,2)   NOT NULL DEFAULT 2000.00,    -- fixed ₹2000 for Spotlight
    payment_id      INT             REFERENCES payments(payment_id),
    is_active       BOOLEAN         NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_promo_dates CHECK (end_date > start_date)
);

CREATE INDEX idx_promo_active ON promo_spotlight (is_active, start_date, end_date);


-- ─── TABLE 15: ADMIN ANALYTICS / LOGS ────────────────────────────────────────

CREATE TABLE admin_logs (
    log_id          SERIAL              PRIMARY KEY,
    admin_id        INT                 NOT NULL REFERENCES users(user_id),
    action_type     admin_action_enum   NOT NULL,
    target_type     VARCHAR(50),
    target_id       INT,
    description     TEXT,
    ip_address      VARCHAR(45),
    created_at      TIMESTAMPTZ         NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_logs_admin  ON admin_logs (admin_id);
CREATE INDEX idx_logs_action ON admin_logs (action_type);


-- ─── EXTRA TABLE A: OTP / CUSTOM AUTH ────────────────────────────────────────
-- Supports email OR phone login with OTP verification.
-- Custom auth system — no Django default auth used.

CREATE TABLE otp_tokens (
    otp_id      SERIAL              PRIMARY KEY,
    user_id     INT                 REFERENCES users(user_id) ON DELETE CASCADE,
    contact     VARCHAR(150)        NOT NULL,    -- the email or phone used
    otp_code    VARCHAR(10)         NOT NULL,
    purpose     otp_purpose_enum    NOT NULL,
    is_used     BOOLEAN             NOT NULL DEFAULT FALSE,
    expires_at  TIMESTAMPTZ         NOT NULL,
    created_at  TIMESTAMPTZ         NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_otp_contact ON otp_tokens (contact, purpose);


-- ─── EXTRA TABLE B: CATEGORY REQUESTS ────────────────────────────────────────
-- Talent can request a new category. Admin approves or rejects.

CREATE TABLE category_requests (
    req_id          SERIAL              PRIMARY KEY,
    requested_by    INT                 NOT NULL REFERENCES users(user_id),
    category_name   VARCHAR(100)        NOT NULL,
    description     TEXT,
    status          category_req_enum   NOT NULL DEFAULT 'Pending',
    admin_note      TEXT,
    reviewed_by     INT                 REFERENCES users(user_id),  -- admin user
    reviewed_at     TIMESTAMPTZ,
    created_at      TIMESTAMPTZ         NOT NULL DEFAULT NOW()
);


-- ─── EXTRA TABLE C: SPOTLIGHT REQUESTS ───────────────────────────────────────
-- Talent requests spotlight → admin approves → talent pays ₹2000 → goes live.
-- Max 6 active spotlights per week enforced at application layer.

CREATE TABLE spotlight_requests (
    spot_req_id     SERIAL              PRIMARY KEY,
    talent_id       INT                 NOT NULL REFERENCES talent_profiles(talent_id),
    status          spotlight_req_enum  NOT NULL DEFAULT 'Pending',
    admin_note      TEXT,
    reviewed_by     INT                 REFERENCES users(user_id),
    reviewed_at     TIMESTAMPTZ,
    payment_id      INT                 REFERENCES payments(payment_id),
    week_start      DATE,               -- which week this spotlight is for
    created_at      TIMESTAMPTZ         NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ         NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_spot_req_status ON spotlight_requests (status);
CREATE INDEX idx_spot_req_week   ON spotlight_requests (week_start);


-- ─── TRIGGER: auto-update updated_at ─────────────────────────────────────────

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_talent_updated_at
    BEFORE UPDATE ON talent_profiles
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_bookings_updated_at
    BEFORE UPDATE ON bookings
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_events_updated_at
    BEFORE UPDATE ON event_requests
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_spot_req_updated_at
    BEFORE UPDATE ON spotlight_requests
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();


-- ─── TRIGGER: auto-update avg_rating on talent_profiles ──────────────────────

CREATE OR REPLACE FUNCTION update_talent_avg_rating()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE talent_profiles
    SET avg_rating = (
        SELECT COALESCE(AVG(rating), 0.0)
        FROM ratings_reviews
        WHERE talent_id = NEW.talent_id
    )
    WHERE talent_id = NEW.talent_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_update_avg_rating
    AFTER INSERT OR UPDATE ON ratings_reviews
    FOR EACH ROW EXECUTE FUNCTION update_talent_avg_rating();


-- ─── SEED DATA ────────────────────────────────────────────────────────────────

INSERT INTO talent_categories (category_name, description) VALUES
    ('Singer',       'Vocal performers for events, recordings, and collaborations'),
    ('Dancer',       'Classical, contemporary, and folk dance performers'),
    ('Painter',      'Visual artists specializing in canvas, mural, and digital art'),
    ('Musician',     'Instrumentalists covering all genres and instruments'),
    ('Actor',        'Stage and screen performers for plays and short films'),
    ('Photographer', 'Event, portrait, and commercial photography professionals'),
    ('Chess Player', 'Competitive chess players and coaches'),
    ('Teacher',      'Tutors and coaches for academic and skill-based subjects'),
    ('Comedian',     'Stand-up and improv performers for live events'),
    ('Fitness Coach','Personal trainers and group fitness instructors');
