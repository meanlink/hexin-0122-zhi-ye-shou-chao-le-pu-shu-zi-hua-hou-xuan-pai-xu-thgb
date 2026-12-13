CREATE TABLE page_assemblies (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "goal" TEXT REFERENCES page_requests(record_id) NOT NULL,
    "approved_by" TEXT CHECK (length(trim(approved_by)) BETWEEN 2 AND 50) NOT NULL,
    "gap_budget" INTEGER CHECK ("gap_budget" BETWEEN 0 AND 20) NOT NULL
);
CREATE INDEX page_assemblies_by_goal
    ON page_assemblies ("goal", record_id);

CREATE TABLE page_assemblies_revisions (
    record_id TEXT NOT NULL REFERENCES page_assemblies(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER page_assemblies_capture_insert
AFTER INSERT ON page_assemblies
BEGIN
    INSERT INTO page_assemblies_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('goal', new."goal", 'approved_by', new."approved_by", 'gap_budget', new."gap_budget"));
END;
CREATE TRIGGER page_assemblies_capture_revision
AFTER UPDATE ON page_assemblies
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO page_assemblies_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('goal', new."goal", 'approved_by', new."approved_by", 'gap_budget', new."gap_budget"));
END;
