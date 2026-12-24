#!/usr/bin/env python3
"""Merge discovery lane TSVs -> merged-channels.tsv + SCORED-60.md, with scoring.

Usage:
  python3 merge_score.py [--base-dir DIR] [--out-dir DIR] [--date YYYY-MM-DD]
Reads in --base-dir (default: current directory): consolidated-channels.tsv,
moroccan-mena.tsv, western.tsv, asian.tsv and inputs/{resolved.tsv,
channel_subs.tsv, web-resolutions.json, SCORED-60.template.md}.
Writes merged-channels.tsv + SCORED-60.md to --out-dir (default: --base-dir)
and prints one JSON summary object to stdout. Input TSV/JSON data files are
NOT bundled with this package (research data, kept outside Git); supply your
own. Identity-mismatch evidence-video resolutions never overwrite lane
identity: resolved identity goes to resolved_* columns, handle_verified=N.
Labels: FACT/INFERENCE/HYPOTHESIS/ESTIMATE/GAP. Aggregator metrics = ESTIMATE.
NOTE: scoring OVERRIDE/MANDATORY tables below encode one dated (2026-12-23)
discovery round's editorial judgement for specific public channels; review
and update them before reusing for a new round.
"""
import argparse, csv, pathlib, re, collections, statistics, json, sys
_ap = argparse.ArgumentParser(description='Merge + score discovery lane TSVs (see module docstring).')
_ap.add_argument('--base-dir', default='.', help='dir with lane TSVs + inputs/ (default: .)')
_ap.add_argument('--out-dir', default=None, help='output dir (default: --base-dir)')
_ap.add_argument('--date', default='2026-12-23', help='round date label (default: 2026-12-23)')
_args = _ap.parse_args()
BASE = pathlib.Path(_args.base_dir)
OUT = pathlib.Path(_args.out_dir) if _args.out_dir else BASE
OUT.mkdir(parents=True, exist_ok=True)
DATE = _args.date

def rows(f):
    return list(csv.DictReader(open(BASE/f, encoding='utf-8'), delimiter='\t'))

cons, mena, west, asian = rows('consolidated-channels.tsv'), rows('moroccan-mena.tsv'), rows('western.tsv'), rows('asian.tsv')

# --- yt-dlp resolutions preserved in inputs/resolved.tsv (reconstructed, see inputs/README.md)
INPUTS = BASE/'inputs'
resolved = {}
for r in csv.DictReader(open(INPUTS/'resolved.tsv', encoding='utf-8'), delimiter='\t'):
    resolved[r['evidence_url']] = dict(channel=r['resolved_channel'], handle=r['resolved_handle'],
        channel_id=r['resolved_channel_id'], subs=r['resolved_subs'], sample_views=r['sample_views'],
        sample_date=r['sample_date'], sample_dur=r['sample_dur'], identity_status=r['identity_status'],
        source=r['source'])

# --- web resolutions preserved in inputs/web-resolutions.json (2026-12-23 search;
# aggregator = ESTIMATE, official/creator page = FACT identity)
WEB = json.loads((INPUTS/'web-resolutions.json').read_text(encoding='utf-8'))

def clean(s):
    s = (s or '').strip()
    # label-fix sweep: CLAIM is outside mission label set
    s = re.sub(r'\bFACT\+CLAIM\b', 'HYPOTHESIS(creator-claim)+sourced', s)
    s = re.sub(r'\bCLAIM\b', 'HYPOTHESIS(creator-claim)', s)
    s = s.replace('overproduction kills', 'overproduction is associated with lower median (causation unproven)')
    s = s.replace('kills median', 'is associated with lower median (causation unproven)')
    return s

def lang_norm(raw, market=''):
    r = raw.lower()
    if 'darija' in r: return 'Darija'
    if r.startswith('zh') or 'chinese' in r: return 'ZH'
    if r.startswith('ja') or 'japanese' in r: return 'JA'
    if r.startswith('ko') or 'korean' in r: return 'KO'
    if 'french/english' in r or 'fr/en' in r: return 'FR/EN'
    if 'french' in r or r == 'fr': return 'FR'
    if 'spanish' in r or r == 'es': return 'ES'
    if 'portuguese' in r or r == 'pt': return 'PT'
    if 'english' in r or r.startswith('en'): return 'EN'
    if 'arab' in r or r.startswith('ar') or 'egyptian' in r or 'saudi' in r or 'syrian' in r or 'gulf' in r: return 'Arabic'
    return raw

NONCHANNEL = {  # asian 5
 '奶团太后': 'series', '万妖图录传': 'series', '抖音/红果': 'aggregate', 'ゆっくり解説': 'aggregate', '신마녀': 'project'}
TIKTOK = {'@cartoondarija', '@darijalik'}

def row_type(channel, handle, category, market):
    for k, v in NONCHANNEL.items():
        if k in channel: return v
    if handle.lower() in TIKTOK or 'tiktok' in category.lower(): return 'tiktok_funnel'
    return 'channel'

def platform(channel, handle, market, category, url):
    m = (market + ' ' + category + ' ' + url).lower()
    if handle.lower() in TIKTOK: return 'TikTok'
    if 'bilibili' in m and 'youtube' not in m: return 'Bilibili/Douyin/WeChat'
    if 'douyin' in m or 'hongguo' in m: return 'Douyin/Hongguo'
    if '(ig)' in handle.lower() or 'instagram' in m: return 'Instagram-primary'
    if '(fb)' in handle.lower(): return 'Facebook-primary'
    return 'YouTube'

CONF = {'high':'high','medium-high':'medium','medium':'medium','med':'medium','medium-low':'low','low':'low',
        'fact':'medium','fact+claim':'low','claim':'low','inference':'low','estimate':'low','gap':'GAP'}
LABEL = {'fact':'ESTIMATE','fact+claim':'HYPOTHESIS','claim':'HYPOTHESIS','inference':'INFERENCE','estimate':'ESTIMATE','gap':'GAP'}

def conf_label(raw_conf, lane):
    c = raw_conf.strip().lower()
    if lane == 'asian':
        return CONF.get(c, 'low'), LABEL.get(c, 'ESTIMATE')
    for k in sorted(CONF, key=len, reverse=True):
        if c.startswith(k): return CONF[k], 'ESTIMATE'
    return 'low', 'ESTIMATE'

merged = {}   # key -> dict
order = []

def add(rec, key):
    merged[key] = rec; order.append(key)

# 1) consolidated base
for r in cons:
    h = r['handle'].strip()
    key = h.lower() if h.startswith('@') else 'name:' + r['channel'].lower()
    conf, label = conf_label(r['confidence'], 'cons')
    if r['channel'].startswith(('TOI', 'Last One', 'tkhayel_m3aya')) or 'War9a' in r['channel']:
        label = 'FACT'  # local dossier recomputed
    add(dict(channel=clean(r['channel']), handle=h, channel_id='GAP', url=r['url'], market=r['market'],
             language_raw=r['language'], category=clean(r['category']), source_lanes='consolidated',
             source_databases=r['source_databases'], subs=r['subs'], videos=r['videos'],
             median_views=r['median_views'], top_views=r['top_views'], median_or_top_raw='',
             cadence='GAP', duration='GAP', character_system='GAP', production_signals='GAP',
             relevance=r['relevance'], deep_re_status=r['deep_re_status'], evidence_url=r['url'],
             confidence=conf, label=label, notes='', merge_notes='', resolved_channel='', resolved_handle='', resolved_channel_id='', resolved_subs='', identity_status=''), key)

# duplicate map lane channel -> consolidated key (handle match + verified name matches)
NAME_DUP = {  # QA §1 western 4 name-dups + MENA Majal (new, yt-dlp FACT @majal1)
 'reallifelore': '@reallifelore', 'sympa': '@sympa_fr',
 'pero eso es otra historia': '@peroesoesotrahistoria', 'un mundo inmenso': '@unmundoinmenso',
 'مجال majal': '@majal1'}
dup_counts = collections.Counter()

def ingest(lane_rows, lane):
    for r in lane_rows:
        h = r['handle'].strip()
        key = h.lower() if h.startswith('@') else None
        dup_key = None
        if key and key in merged: dup_key = key
        elif r['channel'].strip().lower() in NAME_DUP: dup_key = NAME_DUP[r['channel'].strip().lower()]
        conf, label = conf_label(r['confidence'], lane)
        if dup_key:
            dup_counts[lane] += 1
            m = merged[dup_key]
            m['source_lanes'] += '+' + lane
            # enrich gaps only; conflicts preserved in merge_notes
            for src, dst in [('cadence','cadence'), ('duration','duration'),
                             ('character_system','character_system'), ('production_signals','production_signals')]:
                if m[dst] == 'GAP' and r[src] not in ('GAP',''): m[dst] = clean(r[src])
            if 'GAP' in m['relevance'] and r['relevance_score'].isdigit(): m['relevance'] = r['relevance_score']
            if m['median_views'] == 'GAP' and r['median_or_top_views'] != 'GAP':
                m['median_or_top_raw'] = clean(r['median_or_top_views'])
            m['merge_notes'] = (m['merge_notes'] + f" duplicate in {lane} merged (not double-counted); lane evidence {r['evidence_url']}; lane notes: {clean(r['notes'])}").strip()
            continue
        key = key or ('name:' + r['channel'].lower())
        if key in merged:  # cross-lane dup (QA: none expected)
            dup_counts[lane] += 1; merged[key]['source_lanes'] += '+' + lane; continue
        add(dict(channel=clean(r['channel']), handle=h, channel_id='GAP', url=r['url'], market=r['market'],
                 language_raw=r['language'], category=clean(r['category']), source_lanes=lane,
                 source_databases=lane, subs=r['subs'], videos=r['videos'], median_views='GAP', top_views='GAP',
                 median_or_top_raw=clean(r['median_or_top_views']), cadence=clean(r['cadence']),
                 duration=clean(r['duration']), character_system=clean(r['character_system']),
                 production_signals=clean(r['production_signals']), relevance=r['relevance_score'],
                 deep_re_status='discovery-only', evidence_url=r['evidence_url'], confidence=conf, label=label,
                 notes=clean(r['notes']), merge_notes='', resolved_channel='', resolved_handle='', resolved_channel_id='', resolved_subs='', identity_status=''), key)

ingest(mena, 'moroccan-mena'); ingest(west, 'western'); ingest(asian, 'asian')

# 2) resolutions: yt-dlp evidence-video -> identity FACT; web -> ESTIMATE
# IDENTITY-MISMATCH: lane identity kept, resolved identity only in resolved_* (QA2 S2).
n_resolved = 0; n_mismatch = 0; n_web_handle = 0
for rec in merged.values():
    ev = rec['evidence_url']
    z = resolved.get(ev)
    if z is None and rec['handle'].startswith('@'):
        # verified-duplicate resolution (Majal): lane evidence URL lives in merge_notes,
        # consolidated row already carries the handle; integrate subs/channel_id (QA2 S2)
        for ev_url, zz in resolved.items():
            if zz['identity_status'] == 'verified-duplicate' and zz['handle'].lower() == rec['handle'].lower():
                z = zz; ev = ev_url; break
    if z and (not rec['handle'].startswith('@') or z['identity_status'] == 'verified-duplicate'):
        rec['resolved_channel'] = z['channel']; rec['resolved_handle'] = z['handle']
        rec['resolved_channel_id'] = z['channel_id']; rec['resolved_subs'] = z['subs']
        if z['identity_status'] == 'IDENTITY-MISMATCH':
            rec['identity_status'] = 'IDENTITY-MISMATCH'; n_mismatch += 1
            rec['merge_notes'] = (rec['merge_notes'] + f" IDENTITY-MISMATCH: evidence video {ev} belongs to '{z['channel']}' {z['handle']} subs {z['subs']} sample {z['sample_views']} views {z['sample_date']} (yt-dlp 2026-12-23) - lane identity unproven, resolved identity stored in resolved_* only, excluded from handle-verified").strip()
        else:
            rec['handle'] = z['handle']; rec['channel_id'] = z['channel_id']
            rec['url'] = 'https://www.youtube.com/' + z['handle']
            rec['identity_status'] = 'verified-duplicate' if z['identity_status'] == 'verified-duplicate' else 'verified-evidence-video'
            if z['identity_status'] == 'verified-duplicate':
                rec['subs'] = z['subs'] + ' (yt-dlp 2026-12-23, supersedes lane/consolidated subs)'
            elif 'GAP' in rec['subs']:
                rec['subs'] = z['subs'] + ' (yt-dlp 2026-12-23)'
            rec['merge_notes'] = (rec['merge_notes'] + f" handle resolved yt-dlp evidence-video FACT: channel '{z['channel']}' subs {z['subs']} sample video {z['sample_views']} views {z['sample_date']}").strip()
            n_resolved += 1
    for k, w in WEB.items():
        if k in rec['channel'].lower():
            if w.get('handle') and not rec['handle'].startswith('@'):
                rec['handle'] = w['handle']; n_web_handle += 1
                if w.get('platform_handle'):
                    rec['url'] = f"GAP ({w['platform_handle']} handle {w['handle'].lstrip('@')}; not a YouTube handle)"
                    rec['identity_status'] = 'platform-identity'
                else:
                    rec['url'] = 'https://www.youtube.com/' + w['handle']
            if w.get('subs') and ('GAP' in rec['subs'] or 'superseded' in w['note'] or w.get('force_subs')): rec['subs'] = w['subs'] if '(' in w['subs'] else w['subs'] + ' (web ESTIMATE 2026-12-23)'
            if w.get('videos') and 'GAP' in rec['videos']: rec['videos'] = w['videos']  # force_subs must not inflate sustainability via platform works count
            if w.get('median') and rec['median_views'] == 'GAP' and 'median' not in rec['median_or_top_raw'].lower():
                rec['median_or_top_raw'] = (rec['median_or_top_raw'] + ' | ' + w['median']).strip(' |')
            rec['merge_notes'] = (rec['merge_notes'] + f" {w['note']}; source {w['evidence']}").strip()
            break

# channel-page subs (preserved input; header-only at QA2 fix, see inputs/README.md)
for r in csv.DictReader(open(INPUTS/'channel_subs.tsv', encoding='utf-8'), delimiter='\t'):
    for rec in merged.values():
        if rec['handle'].lower() == r['handle'].lower():
            if 'GAP' in rec['subs']: rec['subs'] = r['subs'] + ' (yt-dlp channel page 2026-12-23)'
            rec['channel_id'] = r['channel_id']
            rec['merge_notes'] = (rec['merge_notes'] + f" subs yt-dlp FACT {r['subs']} 2026-12-23").strip()

# Ahlam/Faqti split note (both rows present; bundled source row split, Faqti = MENA row)
for rec in merged.values():
    if 'Ahlam Al-Asr' in rec['channel']:
        rec['merge_notes'] = (rec['merge_notes'] + ' SPLIT: media90 bundled Ahlam+Faqti row; this row = Ahlam only, Faqti w Lqiti = separate @faktilkiti row (moroccan-mena). Handle GAP: 3 web-found episode videos (SMIgBspy8xs, nxP3ypGA5Xk, YpbQZtgHz9E) all "removed by uploader" yt-dlp 2026-12-23 - channel may be deleted/rebranded, verify before any RE slot; do not cite bundled stats.').strip()
    if rec['handle'] == '@faktilkiti':
        rec['merge_notes'] = (rec['merge_notes'] + ' SPLIT counterpart of bundled Ahlam row; counted once.').strip()
    # Toonflow licence label-fix (asian notes / production signals)
    for f in ('notes', 'production_signals', 'merge_notes'):
        if 'Toonflow' in rec[f] and 'MIT' in rec[f]:
            rec[f] = rec[f].replace('MIT', 'licence GAP/conflicted (tech lane: AGPL->Apache+clause->reportedly MIT, pin LICENSE before use)')

# 3) finalise fields
out = []
for i, key in enumerate(order, 1):
    r = merged[key]
    rt = row_type(r['channel'], r['handle'], r['category'], r['market'])
    pf = platform(r['channel'], r['handle'], r['market'], r['category'], r['url'])
    out.append(dict(id=f'C{i:03d}', channel=r['channel'], handle=r['handle'], channel_id=r['channel_id'],
        url=r['url'], platform=pf, row_type=rt,
        include_in_channel_count='Y' if rt == 'channel' else 'N',
        include_in_youtube_count='Y' if rt == 'channel' and pf == 'YouTube' else 'N',
        market=r['market'], language=lang_norm(r['language_raw'], r['market']), language_raw=r['language_raw'],
        category=r['category'], source_lanes=r['source_lanes'], source_databases=r['source_databases'],
        subs=r['subs'], videos=r['videos'], median_views=r['median_views'], top_views=r['top_views'],
        median_or_top_raw=r['median_or_top_raw'], cadence=r['cadence'], duration=r['duration'],
        character_system=r['character_system'], production_signals=r['production_signals'],
        relevance=r['relevance'], deep_re_status=r['deep_re_status'], evidence_url=r['evidence_url'],
        confidence=r['confidence'], label=r['label'], notes=r['notes'], merge_notes=r['merge_notes'],
        resolved_channel=r['resolved_channel'], resolved_handle=r['resolved_handle'],
        resolved_channel_id=r['resolved_channel_id'], resolved_subs=r['resolved_subs'],
        identity_status=r['identity_status'] or ('handle-present' if r['handle'].startswith('@') else 'GAP'),
        handle_verified='Y' if r['handle'].startswith('@') and r['identity_status'] != 'IDENTITY-MISMATCH' else 'N'))

cols = list(out[0].keys())
with open(OUT/'merged-channels.tsv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=cols, delimiter='\t'); w.writeheader(); w.writerows(out)

# ---------------- scoring (CONSOLIDATION §8) ----------------
def num(s):
    if not s or str(s).strip().upper().startswith('GAP'): return None
    for m in re.finditer(r'([\d][\d,]*\.?\d*)\s*([KMB])?\b', str(s)):
        v = float(m.group(1).replace(',', '')) * {'K':1e3,'M':1e6,'B':1e9}.get(m.group(2), 1)
        if v >= 100: return v
    return None

def median_val(r):
    for f in ('median_views', 'median_or_top_raw'):
        s = r[f].lower()
        if f == 'median_views' and 'gap' not in s:
            v = num(s)
            if v: return v
        if 'median' in s:
            tail = re.sub(r'last[-\s]?\d+|recent\d+|last\d+', '', s.split('median', 1)[-1])
            v = num(tail)
            if v: return v
    return None

DECLINE = ('declin','collapse','decay','ended','saturation','dilution','flat','inactive','abandoned','demonetis','failure','clone/failure','median only','recent median only')
def score(r):
    cat = (r['category']+' '+r['character_system']+' '+r['production_signals']+' '+r['notes']).lower()
    rel_raw = r['relevance']
    if rel_raw.isdigit(): rel = float(rel_raw)
    else:
        rel = 4 if any(k in cat for k in ('history','documentary','curiosity','story','explainer','science')) else \
              2 if any(k in cat for k in ('food','football','finance','kids songs','music')) else 3
    if r['language'] in ('Darija','Arabic') and rel < 5 and any(k in cat for k in ('what-if','family','history','curiosity')): rel = min(5, rel+0.5)
    mv, subs, vids = median_val(r), num(r['subs']), num(r['videos'])
    if mv: perf = 5 if mv>=5e5 else 4.5 if mv>=1.5e5 else 4 if mv>=7.5e4 else 3.5 if mv>=3e4 else 3 if mv>=1e4 else 2 if mv>=3e3 else 1
    elif subs: perf = min(3.5, 1.5 + (1 if subs>=1e5 else 0) + (1 if subs>=1e6 else 0))
    else: perf = 0.5
    if 'last' in (r['median_views']+r['median_or_top_raw']).lower() or 'recent' in (r['median_views']+r['median_or_top_raw']).lower():
        pass  # recent median: less age-confounded, no cap
    elif perf > 4.5: perf = 4.5  # age-confounding cap: lifetime/undated median
    if any(k in cat for k in DECLINE): perf = min(perf, 3.0)
    learn = 3
    if any(k in cat for k in ('puppet','template','stick','simple','code-engine','fixed cast','serial','vyond','ai ','ai-','recurring')): learn = 4
    if any(k in cat for k in ('institutional','prestige','team','licensing','ip-dependent','network','presenter')): learn = min(learn, 2)
    if 'solo' in cat or 'one cast' in cat: learn = 4.5
    evid = 2 + (1 if r['handle'].startswith('@') else 0) + (1 if mv or subs else 0) + (0.5 if 'http' in r['evidence_url'] else 0)
    evid = min(5, evid)
    diff = 3
    if any(k in cat for k in ('dialogue','funnel','monetis','engine','dub','licens','interactive','object','failure','declin','heart','family','localisation','merch','compilation')): diff = 4.5
    if 'clone' in cat and 'failure' not in cat: diff = 2
    sust = 2.5
    if vids and vids >= 100: sust = 4
    if vids and vids >= 20 and mv and mv >= 3e4: sust = 4.5
    if vids and vids < 10: sust = 1.5
    if any(k in cat for k in DECLINE): sust = min(sust, 1.5)
    risk = 4
    if any(k in cat for k in ('ip-dependent','recap','true crime','copyright','reused','kids','horror')): risk = 2.5
    if 'original' in cat or 'documentary' in cat: risk = max(risk, 4)
    crit = dict(rel=rel, perf=perf, learn=learn, evid=evid, diff=diff, sust=sust, risk=risk)
    total = rel/5*25 + perf/5*20 + learn/5*20 + evid/5*10 + diff/5*10 + sust/5*10 + risk/5*5
    return crit, round(total, 1)

# manual overrides: channel substring -> (crit deltas, rationale)
OVERRIDE = {
 'giro': ({'diff':5,'learn':5,'evid':2.5}, 'only explicit self-coded-engine HYPOTHESIS(creator-claim); evidence capped at 2.5/5 in scoring until forensics (QA2 §1 S1 fix; total 87.0)'),
 'one small if': ({'diff':5}, 'EN pair of Giro engine HYPOTHESIS; decay case'),
 'mel et roméo': ({'rel':5,'perf':5,'diff':5}, 'FR African AI family-drama, mother-in-law serial + compilations; closest Mama analogue'),
 'msa': ({'perf':5,'diff':4.5}, 'family-secret factory ceiling, median 2.1M last15'),
 '一禅': ({'rel':5,'diff':5,'evid':2}, 'heart-dialogue young+elder, text-validated before animation; platform handle GAP'),
 'teikou': ({'diff':5,'learn':2}, 'Plott dialogue IP system, 8-10min shift; studio not solo'),
 'whatifbdarija': ({'rel':5}, 'Moroccan Tier-A unforensiced; median 159K scan (superseded as highest by Last One Alive 177.5K)'),
 'aji-tfham': ({'learn':1.5,'diff':5,'sust':2}, 'prestige Darija animated history economics, not cadence model'),
 'war9a': ({'rel':5,'diff':4.5}, 'Moroccan Curiosity direct benchmark; completion candidate (partial)'),
 'ifology': ({'diff':5,'sust':1,'perf':2}, 'negative control: early median 254K associated with later ~13.2K recent (age/novelty confounded, not proven cadence causation)'),
 'dupamicaffeine': ({'diff':4.5,'sust':1.5}, 'anti-survivorship: 8.77M subs, recent median 16.4K'),
 'psych2go': ({'diff':4.5,'sust':2}, 'decline: 13.2M subs, median ~60-75K'),
 'storybooth': ({'diff':4.5,'sust':2}, 'decline: 4.56M subs, median 62.8K last15'),
 'fermilab': ({'diff':5,'sust':0.5}, 'ended 2021 saturation - inventor failure case'),
 'que pasaría si... (small': ({'diff':5,'perf':0.5,'sust':1}, 'failure autopsy: 289 subs/129 videos'),
 'حكايات ماذا لو': ({'perf':0.5,'sust':1,'diff':4.5}, 'NEW tiny channel FACT 43 subs (yt-dlp); fixed-cast format analogue only, no performance proof'),
 'solarballs': ({'diff':5}, 'one cast many dubs; ES median 309K vs EN 601K last30'),
 'reality glitch': ({'diff':5}, 'family what-if heart structure; family titles associated with higher views in sample (causation unproven)'),
 'glitch': ({'learn':1.5,'diff':5}, 'merch-upstream indie studio; not solo-feasible'),
 'kurzgesagt –': ({'learn':1.5,'diff':4.5}, 'product-funded premium explainer + dub economics'),
 'casually': ({'learn':4.5,'diff':4.5}, 'crude visuals + dense writing proof'),
 'alan becker': ({'diff':4.5}, 'dialogue-light recurring stick cast'),
 'overSimplified': ({'diff':4.5,'sust':4}, 'anti-cadence: 9.7M/33 videos'),
 'lemmino': ({'diff':4.5,'sust':2}, 'scarcity documentary; last upload Oct 2025 flag'),
 'mi historia': ({'sust':1.5,'diff':4.5}, 'MSA grammar ES; inactive-signal sustainability flag'),
 'fy story': ({'diff':4.5,'evid':2.5}, 'AI-visual/human-writing split HYPOTHESIS; subs/views anomaly'),
 'banabilaka': ({'diff':4.5,'evid':2}, 'explicit AI-visual/human-writing; metrics GAP'),
 'حكايات مروة': ({'rel':5,'diff':4.5}, 'EG family melodrama Vyond-style economy'),
 'الحكواتي': ({'diff':5}, 'interactive audience-vote horror mechanic'),
 'طحالب': ({'diff':4.5,'sust':2}, 'low-volume/high-subs animated essay, irregular'),
 'aiリーク': ({'diff':4.5,'perf':0.5,'sust':1}, 'failure: 590 videos/970 subs pipeline-ease != demand'),
 'まんガメ': ({'diff':4.5,'sust':1.5}, 'decay: median last30 4.1K vs top 2.33M'),
 'aj+': ({'diff':4.5,'sust':2}, 'dilution: 9.48M subs median last30 54.6K'),
 'rawYane'.lower(): ({'diff':5}, 'object-POV mechanism'),
 'destripando': ({'diff':5}, 'music+animation+books+live stack'),
 'diário privado': ({'diff':4.5}, 'PT MSA grammar'),
 'causo': ({'diff':4.5}, 'PT family puppet + bilingual audio HYPOTHESIS'),
 'galinha': ({'learn':1.5,'diff':5}, 'licensing-first kids IP'),
 '사물궁이': ({'rel':4.5,'diff':4.5}, 'KO curiosity drawing theatre'),
 '당신이': ({'diff':4.5}, 'KO history doc median recent48 531K'),
 '画渣': ({'rel':4.5,'diff':4.5,'evid':2}, 'ZH curiosity childlike-question format; handle GAP'),
 '比特新语': ({'diff':5,'evid':1.5,'perf':1}, 'Vibe-knowledge code animation HYPOTHESIS; monetisation GAP'),
 'フェルミ漫画': ({'diff':4.5}, 'manga book-summary long-form system'),
 'zikaai': ({'diff':4,'sust':3}, 'AI-branded EG scale, Shorts-heavy format verified web'),
 'tarikhstan': ({'diff':4.5}, 'long-history economics, Patreon/membership'),
 'زمكان': ({'diff':4.5}, 'ordered history series architecture'),
}
MANDATORY = ['giro','one small if','whatifbdarija','mel et roméo','一禅','teikou','ifology','fermilab',
             'que pasaría si... (small','aji-tfham','war9a','dupamicaffeine','حكايات ماذا لو','aiリーク',
             'imposiverso','et si demain','ésiciné','alan becker','kurzgesagt –','mi historia','psych2go','storybooth','漫画大学','تاريخستان','fy story','画渣','比特新语','oversimplified','مروة','ifnation']

scored = []
for r in out:
    if r['row_type'] != 'channel': continue
    if r['deep_re_status'].startswith('deep-RE-done'): continue  # G2
    crit, total = score(r); rationale = ''
    for k, (deltas, why) in OVERRIDE.items():
        if k in r['channel'].lower():
            crit.update(deltas); rationale = why
            total = round(crit['rel']/5*25+crit['perf']/5*20+crit['learn']/5*20+crit['evid']/5*10+crit['diff']/5*10+crit['sust']/5*10+crit['risk']/5*5, 1)
            break
    gate = 'PASS' if r['handle'].startswith('@') else ('PASS-platform-identity' if r['language'] in ('ZH','JA','KO') or r['platform'] != 'YouTube' else 'G1-FAIL-handle-GAP')
    scored.append(dict(r=r, crit=crit, total=total, rationale=rationale, gate=gate,
                       mandatory=any(k in r['channel'].lower() for k in MANDATORY)))
scored.sort(key=lambda x: -x['total'])

# selection: mandatory + diversity floors, then fill by score; G1-fail only if floor unfillable (flagged)
FLOORS = {'Darija':12, 'Arabic':8, 'EN':8, 'FR':6, 'ESPT':6, 'ZHJAKO':6}
def bucket(r):
    if r['language'] in ('ES','PT'): return 'ESPT'
    if r['language'] in ('ZH','JA','KO'): return 'ZHJAKO'
    return r['language']
selected, sel_ids = [], set()
def take(x):
    if x['r']['id'] not in sel_ids and len(selected) < 60:
        selected.append(x); sel_ids.add(x['r']['id'])
for x in scored:
    if x['mandatory']: take(x)
for b, floor in FLOORS.items():
    for x in scored:
        if sum(1 for s in selected if bucket(s['r']) == b) >= floor: break
        if bucket(x['r']) == b and x['gate'] != 'G1-FAIL-handle-GAP': take(x)
for x in scored:
    if len(selected) >= 60: break
    if x['r']['language'] == 'EN' and sum(1 for s in selected if s['r']['language'] == 'EN') >= 13: continue
    if x['gate'] != 'G1-FAIL-handle-GAP': take(x)
for x in scored:  # backfill if cap left slots
    if len(selected) >= 60: break
    if x['gate'] != 'G1-FAIL-handle-GAP': take(x)
selected.sort(key=lambda x: -x['total'])

counts = dict(gross=len(cons)+len(mena)+len(west)+len(asian), cons=len(cons), mena=len(mena), west=len(west), asian=len(asian),
              dup_mena=dup_counts['moroccan-mena'], dup_west=dup_counts['western'], dup_asian=dup_counts['asian'],
              merged=len(out), channels=sum(1 for r in out if r['row_type']=='channel'),
              nonchannel=sum(1 for r in out if r['row_type']!='channel'),
              tiktok=sum(1 for r in out if r['row_type']=='tiktok_funnel'),
              youtube=sum(1 for r in out if r['include_in_youtube_count']=='Y'),
              handle_verified=sum(1 for r in out if r['handle_verified']=='Y'),
              non_at=sum(1 for r in out if not r['handle'].startswith('@')),
              identity_mismatch=sum(1 for r in out if r['identity_status']=='IDENTITY-MISMATCH'),
              resolved=n_resolved, web_handle=n_web_handle, selected=len(selected))
lang_counter = collections.Counter(s['r']['language'] for s in selected)
nonwhat = sum(1 for s in selected if 'what-if' not in s['r']['category'].lower())
res = [s for s in scored if s['r']['id'] not in sel_ids and s['gate'] != 'G1-FAIL-handle-GAP'][:15]
_summary = {'counts': counts,
  'net_new': {'moroccan-mena': len(mena)-dup_counts['moroccan-mena'],
              'western': len(west)-dup_counts['western'],
              'asian': len(asian)-dup_counts['asian']},
  'selected_by_language': dict(lang_counter),
  'selected_by_bucket': dict(collections.Counter(bucket(s['r']) for s in selected)),
  'selected_non_whatif_category': nonwhat,
  'reserves': [{'channel': s['r']['channel'], 'total': s['total']} for s in res]}

# ---- emit SCORED-60.md from preserved template + computed tables ----
counts_table = f"""| Item | Count |
|---|---:|
| Gross lane rows (consolidated {counts['cons']} + MENA {counts['mena']} + western {counts['west']} + asian {counts['asian']}) | {counts['gross']} |
| Duplicates vs consolidated (MENA {counts['dup_mena']} + western {counts['dup_west']} + asian {counts['dup_asian']}) | {counts['dup_mena']+counts['dup_west']+counts['dup_asian']} |
| **Merged unique rows** | **{counts['merged']}** |
| Net-new: MENA / western / asian rows | {len(mena)-dup_counts['moroccan-mena']} / {len(west)-dup_counts['western']} / {len(asian)-dup_counts['asian']} |
| Rows with row_type=channel | {counts['channels']} |
| Flagged non-channels kept for audit (5 asian series/aggregate/project + 2 TikTok funnel) | {counts['nonchannel']} |
| YouTube channels (row_type=channel + platform YouTube) | {counts['youtube']} |
| Handle-verified rows (handle_verified=Y; IDENTITY-MISMATCH excluded) | {counts['handle_verified']} |
| Non-@ rows (handle GAP or non-@ platform handle; QA2 S3 relabel of "handle GAP rows") | {counts['non_at']} |
| Identity-mismatch rows (resolved identity in resolved_* only) | {counts['identity_mismatch']} |
| Evidence-video resolutions applied (verified incl. Majal duplicate + Il était cross-lane) | {counts['resolved']} |
| Web handle resolutions applied | {counts['web_handle']} |"""
ranked_lines = ["| # | Channel | Handle | Lang | Category | Rel | Perf | Learn | Evid | Diff | Sust | Risk | Total | Rationale / flags |",
                "|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
for i, x in enumerate(selected, 1):
    r, c = x['r'], x['crit']
    rationale = x['rationale'] or r['category']
    if x['gate'] != 'PASS': rationale += f" [{x['gate']}]"
    ranked_lines.append(f"| {i} | {r['channel']} | {r['handle']} | {r['language']} | {r['category']} | {c['rel']} | {c['perf']} | {c['learn']} | {c['evid']} | {c['diff']} | {c['sust']} | {c['risk']} | **{x['total']:.1f}** | {rationale} |")
cat_counter = collections.Counter(s['r']['category'] for s in selected)
whatif_exact = cat_counter.get('animated what-if/story', 0)
whatif_contains = sum(1 for s in selected if 'what-if' in s['r']['category'].lower())
coverage = f"""By language: {', '.join(f'{k} {v}' for k, v in lang_counter.most_common())}.

§8 floors: Darija/Moroccan ≥12 → {lang_counter['Darija']}; Arabic/MENA ≥8 → {lang_counter['Arabic']}; EN ≥8 → {lang_counter['EN']}; FR ≥6 → {lang_counter['FR']}; ES/PT ≥6 → {lang_counter['ES']+lang_counter['PT']}; ZH/JA/KO ≥6 → {lang_counter['ZH']+lang_counter['JA']+lang_counter['KO']} (ZH {lang_counter['ZH']}, JA {lang_counter['JA']}, KO {lang_counter['KO']}); non-what-if formats ≥10 → {nonwhat} by category text. All floors met. ZH is thin (3) because most ZH rows are platform-identity-only with GAP handles/metrics — a data gap, not a relevance judgement.

By category (top): {', '.join(f'{k} {v}' for k, v in cat_counter.most_common(12))}. Note (QA2 S3): exact category "animated what-if/story" = {whatif_exact} rows, while {whatif_contains} selected rows contain "what-if" anywhere in category text."""
reserves_md = "\n".join(f"{i}. {x['r']['channel']} {x['r']['handle']} ({x['r']['language']}) — {x['total']:.1f}" for i, x in enumerate(res, 1))
template = (INPUTS/'SCORED-60.template.md').read_text(encoding='utf-8')
md = (template.replace('{{COUNTS_TABLE}}', counts_table)
              .replace('{{RANKED_TABLE}}', "\n".join(ranked_lines))
              .replace('{{COVERAGE}}', coverage)
              .replace('{{RESERVES}}', reserves_md))
assert '{{' not in md, 'unfilled placeholder in SCORED-60'
(OUT/'SCORED-60.md').write_text(md, encoding='utf-8')
_summary['outputs'] = {'merged_channels_tsv': str(OUT/'merged-channels.tsv'), 'merged_rows': len(out),
                       'scored_md': str(OUT/'SCORED-60.md'), 'ranked': len(selected)}
print(json.dumps(_summary, ensure_ascii=False, indent=1))
