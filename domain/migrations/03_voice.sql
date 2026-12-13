CREATE TABLE voice_marks (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "scan" TEXT REFERENCES exposures(record_id) NOT NULL,
    "part" TEXT CHECK ("part" IN ('alto', 'bass', 'soprano', 'tenor')) NOT NULL,
    "first" INTEGER CHECK ("first" BETWEEN 1 AND 999) NOT NULL,
    "last" INTEGER CHECK ("last" BETWEEN 1 AND 999) NOT NULL,
    "confidence" INTEGER CHECK ("confidence" BETWEEN 0 AND 100) NOT NULL
);
CREATE INDEX voice_marks_by_scan
    ON voice_marks ("scan", record_id);

CREATE TABLE voice_marks_revisions (
    record_id TEXT NOT NULL REFERENCES voice_marks(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER voice_marks_capture_insert
AFTER INSERT ON voice_marks
BEGIN
    INSERT INTO voice_marks_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('scan', new."scan", 'part', new."part", 'first', new."first", 'last', new."last", 'confidence', new."confidence"));
END;
CREATE TRIGGER voice_marks_capture_revision
AFTER UPDATE ON voice_marks
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO voice_marks_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('scan', new."scan", 'part', new."part", 'first', new."first", 'last', new."last", 'confidence', new."confidence"));
END;
