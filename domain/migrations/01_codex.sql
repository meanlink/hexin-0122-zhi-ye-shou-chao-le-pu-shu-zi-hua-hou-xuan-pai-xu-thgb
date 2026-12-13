CREATE TABLE codices (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "siglum" TEXT CHECK (length(trim(siglum)) BETWEEN 4 AND 30) NOT NULL,
    "folios" INTEGER CHECK ("folios" BETWEEN 1 AND 999) NOT NULL,
    "first_leaf" INTEGER CHECK ("first_leaf" BETWEEN 1 AND 999) NOT NULL,
    "layout" TEXT CHECK ("layout" IN ('dual', 'single')) NOT NULL,
    "state" TEXT CHECK ("state" IN ('intake', 'closed')) NOT NULL,
    UNIQUE(siglum)
);
CREATE INDEX codices_by_siglum
    ON codices ("siglum", record_id);

CREATE TABLE codices_revisions (
    record_id TEXT NOT NULL REFERENCES codices(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER codices_capture_insert
AFTER INSERT ON codices
BEGIN
    INSERT INTO codices_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('siglum', new."siglum", 'folios', new."folios", 'first_leaf', new."first_leaf", 'layout', new."layout", 'state', new."state"));
END;
CREATE TRIGGER codices_capture_revision
AFTER UPDATE ON codices
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO codices_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('siglum', new."siglum", 'folios', new."folios", 'first_leaf', new."first_leaf", 'layout', new."layout", 'state', new."state"));
END;
