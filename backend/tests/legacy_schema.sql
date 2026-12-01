CREATE TABLE users (
    id INTEGER NOT NULL,
    email VARCHAR(254) NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE handbook_sources (
    id INTEGER NOT NULL,
    edition_name VARCHAR(120) NOT NULL,
    academic_year VARCHAR(20),
    file_name VARCHAR(255),
    source_url VARCHAR(500),
    is_official BOOLEAN NOT NULL,
    verified_on DATE,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_handbook_edition_name UNIQUE (edition_name)
);

CREATE TABLE fee_rules (
    id INTEGER NOT NULL,
    handbook_source_id INTEGER NOT NULL,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    calculation_type VARCHAR(30) NOT NULL,
    amount_paise INTEGER NOT NULL,
    applicability JSON,
    section_ref VARCHAR(120),
    page_number INTEGER,
    verified BOOLEAN NOT NULL,
    verified_on DATE,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_fee_rule_type CHECK (calculation_type IN ('fixed','per_intake_seat')),
    CONSTRAINT ck_fee_rule_amount_nonnegative CHECK (amount_paise >= 0),
    CONSTRAINT ck_fee_rule_verified_needs_source CHECK (verified = 0 OR (section_ref IS NOT NULL AND page_number IS NOT NULL AND verified_on IS NOT NULL)),
    FOREIGN KEY(handbook_source_id) REFERENCES handbook_sources (id) ON DELETE CASCADE
);

CREATE TABLE handbook_chunks (
    id INTEGER NOT NULL,
    handbook_source_id INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    pdf_page_start INTEGER NOT NULL,
    pdf_page_end INTEGER NOT NULL,
    page_label_start VARCHAR(10),
    page_label_end VARCHAR(10),
    chapter VARCHAR(200),
    section VARCHAR(200),
    has_table BOOLEAN NOT NULL,
    reliable BOOLEAN NOT NULL,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_chunk_handbook_index UNIQUE (handbook_source_id, chunk_index),
    CONSTRAINT ck_chunk_page_order CHECK (pdf_page_start <= pdf_page_end),
    FOREIGN KEY(handbook_source_id) REFERENCES handbook_sources (id) ON DELETE CASCADE
);

CREATE TABLE institutions (
    id INTEGER NOT NULL,
    user_id INTEGER,
    name VARCHAR(200) NOT NULL,
    institution_type VARCHAR(40) NOT NULL,
    state VARCHAR(80) NOT NULL,
    city VARCHAR(80) NOT NULL,
    has_existing_aicte_approval BOOLEAN NOT NULL,
    in_special_region BOOLEAN NOT NULL,
    exclusively_for_women BOOLEAN NOT NULL,
    exclusively_for_pwbd BOOLEAN NOT NULL,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_institution_type CHECK (institution_type IN ('government','government_aided','private_self_financing','central_or_state_university','other')),
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE requirements (
    id INTEGER NOT NULL,
    handbook_source_id INTEGER NOT NULL,
    category VARCHAR(40) NOT NULL,
    title VARCHAR(250) NOT NULL,
    explanation TEXT NOT NULL,
    applicability JSON,
    section_ref VARCHAR(120),
    page_number INTEGER,
    verified BOOLEAN NOT NULL,
    verified_on DATE,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_requirement_category CHECK (category IN ('classrooms','laboratories','library','faculty','equipment','other_infrastructure','documentation','eligibility')),
    CONSTRAINT ck_requirement_verified_needs_source CHECK (verified = 0 OR (section_ref IS NOT NULL AND page_number IS NOT NULL AND verified_on IS NOT NULL)),
    FOREIGN KEY(handbook_source_id) REFERENCES handbook_sources (id) ON DELETE CASCADE
);

CREATE TABLE applications (
    id INTEGER NOT NULL,
    institution_id INTEGER NOT NULL,
    handbook_source_id INTEGER,
    proposed_course VARCHAR(200) NOT NULL,
    course_level VARCHAR(30) NOT NULL,
    category VARCHAR(30) NOT NULL,
    proposed_intake INTEGER NOT NULL,
    infrastructure_details JSON,
    status VARCHAR(20) NOT NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_application_level CHECK (course_level IN ('diploma','undergraduate','postgraduate')),
    CONSTRAINT ck_application_category CHECK (category IN ('new_course','increase_intake')),
    CONSTRAINT ck_application_status CHECK (status IN ('draft','in_progress','completed')),
    CONSTRAINT ck_application_intake_positive CHECK (proposed_intake > 0),
    FOREIGN KEY(institution_id) REFERENCES institutions (id) ON DELETE CASCADE,
    FOREIGN KEY(handbook_source_id) REFERENCES handbook_sources (id)
);

CREATE TABLE checklist_items (
    id INTEGER NOT NULL,
    application_id INTEGER NOT NULL,
    requirement_id INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL,
    notes TEXT,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_checklist_application_requirement UNIQUE (application_id, requirement_id),
    CONSTRAINT ck_checklist_status CHECK (status IN ('pending','in_progress','done')),
    FOREIGN KEY(application_id) REFERENCES applications (id) ON DELETE CASCADE,
    FOREIGN KEY(requirement_id) REFERENCES requirements (id) ON DELETE CASCADE
);

CREATE TABLE fee_estimates (
    id INTEGER NOT NULL,
    application_id INTEGER NOT NULL,
    handbook_source_id INTEGER NOT NULL,
    total_paise INTEGER NOT NULL,
    breakdown JSON NOT NULL,
    assumptions JSON NOT NULL,
    has_unverified_fees BOOLEAN NOT NULL,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY(application_id) REFERENCES applications (id) ON DELETE CASCADE,
    FOREIGN KEY(handbook_source_id) REFERENCES handbook_sources (id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);
CREATE INDEX ix_fee_rules_handbook_source_id ON fee_rules (handbook_source_id);
CREATE INDEX ix_handbook_chunks_handbook_source_id ON handbook_chunks (handbook_source_id);
CREATE INDEX ix_institutions_user_id ON institutions (user_id);
CREATE INDEX ix_institutions_name ON institutions (name);
CREATE INDEX ix_requirements_handbook_source_id ON requirements (handbook_source_id);
CREATE INDEX ix_requirements_category ON requirements (category);
CREATE INDEX ix_applications_institution_id ON applications (institution_id);
CREATE INDEX ix_applications_handbook_source_id ON applications (handbook_source_id);
CREATE INDEX ix_checklist_items_requirement_id ON checklist_items (requirement_id);
CREATE INDEX ix_checklist_items_application_id ON checklist_items (application_id);
CREATE INDEX ix_fee_estimates_application_id ON fee_estimates (application_id);