import sqlite3, json

conn = sqlite3.connect('agriguard.db')
conn.row_factory = sqlite3.Row

prefix = '68e34018'
row = conn.execute(
    "SELECT id, disease_name, classification_confidence, severity_pct, full_result FROM scans WHERE id LIKE ?",
    (prefix + '%',)
).fetchone()

if not row:
    print('NOT FOUND, listing last 5:')
    for r in conn.execute('SELECT id, disease_name, classification_confidence FROM scans ORDER BY created_at DESC LIMIT 5').fetchall():
        print(r['id'][:8], '|', r['disease_name'], '|', r['classification_confidence'])
else:
    fr = json.loads(row['full_result']) if row['full_result'] else {}
    raw_sz = len(json.dumps(fr))

    stripped = dict(fr)
    had_mask = False
    had_audio = False
    if 'segmentation' in stripped:
        stripped['segmentation'] = dict(stripped['segmentation'])
        had_mask = 'mask_base64' in stripped['segmentation']
        stripped['segmentation'].pop('mask_base64', None)
    if 'advisory' in stripped:
        stripped['advisory'] = dict(stripped['advisory'])
        had_audio = 'audio_base64' in stripped['advisory']
        stripped['advisory'].pop('audio_base64', None)

    stripped_sz = len(json.dumps(stripped))
    clf = fr.get('classification', {})
    
    print('disease:', row['disease_name'])
    print('confidence:', row['classification_confidence'])
    print('severity_pct:', row['severity_pct'])
    print('Raw full_result size (KB):', round(raw_sz/1024, 1))
    print('Stripped size (KB):', round(stripped_sz/1024, 1))
    print('Had mask_base64:', had_mask)
    print('Had audio_base64:', had_audio)
    print('expert_referral:', clf.get('expert_referral'))
    print('clf keys:', list(clf.keys()))

conn.close()
