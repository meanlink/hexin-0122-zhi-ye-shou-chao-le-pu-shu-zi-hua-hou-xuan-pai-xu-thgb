CREATE TABLE exposures (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "book" TEXT REFERENCES codices(record_id) NOT NULL,
    "start" INTEGER CHECK ("start" BETWEEN 1 AND 999) NOT NULL,
    "end" INTEGER CHECK ("end" BETWEEN 1 AND 999) NOT NULL,
    "dpi" INTEGER CHECK ("dpi" BETWEEN 72 AND 2400) NOT NULL,
    "state" TEXT CHECK ("state" IN ('usable', 'void')) NOT NULL,
    "side" TEXT CHECK ("side" IN ('recto', 'verso')) NOT NULL
);
CREATE INDEX exposures_by_book
    ON exposures ("book", record_id);

CREATE TABLE exposures_revisions (
    record_id TEXT NOT NULL REFERENCES exposures(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER exposures_capture_insert
AFTER INSERT ON exposures
BEGIN
    INSERT INTO exposures_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('book', new."book", 'start', new."start", 'end', new."end", 'dpi', new."dpi", 'state', new."state", 'side', new."side"));
END;
CREATE TRIGGER exposures_capture_revision
AFTER UPDATE ON exposures
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO exposures_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('book', new."book", 'start', new."start", 'end', new."end", 'dpi', new."dpi", 'state', new."state", 'side', new."side"));
END;
