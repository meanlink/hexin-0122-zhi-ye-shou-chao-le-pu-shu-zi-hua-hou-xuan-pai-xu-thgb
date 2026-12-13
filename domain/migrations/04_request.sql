CREATE TABLE page_requests (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "book" TEXT REFERENCES codices(record_id) NOT NULL,
    "part" TEXT CHECK ("part" IN ('alto', 'bass', 'soprano', 'tenor')) NOT NULL,
    "start" INTEGER CHECK ("start" BETWEEN 1 AND 999) NOT NULL,
    "stop" INTEGER CHECK ("stop" BETWEEN 1 AND 999) NOT NULL,
    "minimum_dpi" INTEGER CHECK ("minimum_dpi" BETWEEN 72 AND 1200) NOT NULL,
    "order" TEXT CHECK ("order" IN ('folio', 'paired')) NOT NULL
);
CREATE INDEX page_requests_by_book
    ON page_requests ("book", record_id);

CREATE TABLE page_requests_revisions (
    record_id TEXT NOT NULL REFERENCES page_requests(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER page_requests_capture_insert
AFTER INSERT ON page_requests
BEGIN
    INSERT INTO page_requests_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('book', new."book", 'part', new."part", 'start', new."start", 'stop', new."stop", 'minimum_dpi', new."minimum_dpi", 'order', new."order"));
END;
CREATE TRIGGER page_requests_capture_revision
AFTER UPDATE ON page_requests
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO page_requests_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('book', new."book", 'part', new."part", 'start', new."start", 'stop', new."stop", 'minimum_dpi', new."minimum_dpi", 'order', new."order"));
END;
