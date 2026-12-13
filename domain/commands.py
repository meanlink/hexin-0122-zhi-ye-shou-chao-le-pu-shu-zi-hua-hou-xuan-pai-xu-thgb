"""Operations exposed to the HTTP and local CLI dispatchers."""
from domain import codex, exposure, voice, request, assembly

OPERATIONS = {
    'catalog-codex': (codex.create, ("admin", "operator")),
    'codex-signature': (codex.signature, ("admin", "operator", "viewer")),
    'compose-ordered-leaves': (assembly.assemble, ("admin", "operator", "viewer")),
    'file-assembly': (assembly.create, ("admin", "operator")),
    'history-assembly': (assembly.history, ("admin", "operator")),
    'history-codex': (codex.history, ("admin", "operator")),
    'history-exposure': (exposure.history, ("admin", "operator")),
    'history-request': (request.history, ("admin", "operator")),
    'history-voice': (voice.history, ("admin", "operator")),
    'list-assembly': (assembly.list_records, ("admin", "operator", "viewer")),
    'list-codex': (codex.list_records, ("admin", "operator", "viewer")),
    'list-exposure': (exposure.list_records, ("admin", "operator", "viewer")),
    'list-request': (request.list_records, ("admin", "operator", "viewer")),
    'list-voice': (voice.list_records, ("admin", "operator", "viewer")),
    'mark-voice': (voice.create, ("admin", "operator")),
    'request-voice-pages': (request.create, ("admin", "operator")),
    'scan-leaves': (exposure.dimensions, ("admin", "operator", "viewer")),
    'scan-voice-shortlist': (request.sketch, ("admin", "operator", "viewer")),
    'submit-scan': (exposure.create, ("admin", "operator")),
    'voice-intervals': (voice.intervals, ("admin", "operator", "viewer")),
    'void-scan': (exposure.change, ("admin",)),
}

NO_REPLAY = ('codex-signature', 'compose-ordered-leaves', 'history-assembly', 'history-codex', 'history-exposure', 'history-request', 'history-voice', 'list-assembly', 'list-codex', 'list-exposure', 'list-request', 'list-voice', 'scan-leaves', 'scan-voice-shortlist', 'voice-intervals')
