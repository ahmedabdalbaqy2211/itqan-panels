/* قسم يوتيوب — بيقرأ data/youtube.json ويحطه جوه صفحة اللوحة.
   مفيش أي رقم هنا: كل الأرقام بتيجي من الملف اللي الـworkflow بيكتبه من يوتيوب. */
(function () {
  var CSS = ''
    + '#ytx{--ink:#0d1e30;--ink3:#44617f;--gold:#c9a227;--goldDk:#9c7d1b;--ivory:#f7f2e7;--ivory2:#f3ecdb;--hair:rgba(13,30,48,.1);--line:rgba(201,162,39,.45);'
    + 'background:#fff;border:1px solid var(--hair);border-radius:22px;padding:18px;margin:18px auto;max-width:1100px;color:var(--ink);'
    + 'font-family:"Cairo","Segoe UI",system-ui,sans-serif;box-shadow:0 10px 30px rgba(13,30,48,.10);direction:rtl;text-align:right}'
    + '#ytx *{box-sizing:border-box}'
    + '#ytx{width:100%}'
    + '#plx{width:100%}'
    + '#ytx .tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:4px}'
    + '#ytx .tile{border:1px solid rgba(13,30,48,.12);border-radius:16px;padding:11px 12px;background:#f7f2e7;min-height:116px;display:flex;flex-direction:column;justify-content:space-between;gap:6px}'
    + '#ytx .tile .tn{font-size:12.5px;font-weight:800;color:#44617f}'
    + '#ytx .tile .tv{font-size:clamp(18px,3.4vw,23px);font-weight:900;line-height:1.2;white-space:nowrap}'
    + '#ytx .tile .toff{font-size:11px;font-weight:700;color:#44617f;background:rgba(68,97,127,.12);border-radius:999px;padding:3px 8px;display:inline-block}'
    + '#ytx .tile .tph{height:34px;border-bottom:1px dashed rgba(13,30,48,.2)}'
    + '@media(max-width:560px){#ytx .tiles{grid-template-columns:repeat(2,1fr);gap:8px}#ytx .tile{min-height:104px;padding:9px 10px}}'
    + '#top{min-height:0!important;height:auto!important}'
    + '#app{min-height:0!important}'
    + '#ytx .hd{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:2px}'
    + '#ytx .hd h2{margin:0;font-size:clamp(18px,3.6vw,22px);font-weight:900}'
    + '#ytx .dot{width:11px;height:11px;border-radius:50%;background:#c4302b;flex:0 0 auto}'
    + '#ytx .tag{font-size:11.5px;font-weight:700;border-radius:999px;padding:3px 10px;background:rgba(201,162,39,.16);color:var(--goldDk);border:1px solid var(--line)}'
    + '#ytx .tag.off{background:rgba(68,97,127,.1);color:var(--ink3);border-color:var(--hair)}'
    + '#ytx .sub{margin:2px 0 14px;color:var(--ink3);font-size:13px}'
    + '#ytx .kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:10px;margin-bottom:6px}'
    + '#ytx .kpi{background:var(--ivory2);border:1px solid var(--hair);border-radius:16px;padding:11px 13px;min-height:0!important;height:auto!important}'
    + '#ytx .kpi .lab{font-size:12px;color:var(--ink3);font-weight:600;line-height:1.5}'
    + '#ytx .kpi .val{font-size:clamp(19px,4.4vw,25px);font-weight:900;line-height:1.3}'
    + '#ytx h3{margin:18px 0 2px;font-size:14.5px;font-weight:800}'
    + '#ytx .note{margin:0 0 8px;font-size:12px;color:var(--ink3)}'
    + '#ytx svg{display:block;width:100%;height:auto}'
    + '#ytx table{width:100%;border-collapse:collapse;font-size:13px;margin-top:4px}'
    + '#ytx th,#ytx td{text-align:right;padding:7px 5px;border-bottom:1px solid var(--hair);vertical-align:top}'
    + '#ytx th{font-size:11.5px;color:var(--ink3);font-weight:700;white-space:nowrap}'
    + '#ytx td.num{font-weight:700;white-space:nowrap;font-variant-numeric:tabular-nums}'
    + '#ytx td.title{min-width:120px}'
    + '#ytx .b{font-size:10.5px;font-weight:700;border-radius:999px;padding:2px 8px;white-space:nowrap;display:inline-block}'
    + '#ytx .b.pub{background:rgba(38,128,74,.12);color:#1f6b3f}'
    + '#ytx .b.priv{background:rgba(68,97,127,.12);color:var(--ink3)}'
    + '#ytx .b.sched{background:rgba(201,162,39,.2);color:var(--goldDk)}'
    + '#ytx .msg{background:var(--ivory2);border:1px dashed var(--line);border-radius:14px;padding:14px;font-size:13.5px;color:#1b3a5b}'
    + '#ytx .msg strong{display:block;margin-bottom:4px}'
    + '@media(max-width:560px){#ytx{padding:13px;border-radius:16px;margin:14px 8px}#ytx table{font-size:11.5px}'
    + '#ytx th,#ytx td{padding:6px 3px}#ytx .hideSm{display:none}#ytx .kpis{grid-template-columns:repeat(3,1fr)}'
    + '#ytx .kpi{padding:8px 9px}#ytx .kpi .lab{font-size:10.5px}#ytx .kpi .val{font-size:17px}}';
  CSS += ''
    + '#ytx .bars{display:grid;gap:14px;margin-top:8px}'
    + '#ytx .brow .bt{font-size:12.5px;font-weight:700;line-height:1.7;margin-bottom:5px;overflow-wrap:anywhere}'
    + '#ytx .brow .bline{display:flex;align-items:center;gap:8px}'
    + '#ytx .brow .track{flex:0 0 auto;min-width:6px;background:rgba(13,30,48,.06);border-radius:7px;height:14px}'
    + '#ytx .brow .fill{width:100%;height:14px;border-radius:7px;background:linear-gradient(90deg,#c9a227,#9c7d1b)}'
    + '#ytx .brow .bn{flex:0 0 auto;min-width:60px;white-space:nowrap;text-align:left;font-size:12px;font-weight:800;font-variant-numeric:tabular-nums}'
    + '@media(max-width:560px){#ytx .brow .bt{font-size:11.5px}#ytx .brow .bn{font-size:11px;min-width:52px}}';

  var nf = new Intl.NumberFormat('ar-EG');
  var LAST = null;
  function n(v) { return nf.format(Number(v) || 0); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }
  function arDate(iso) {
    var d = new Date(iso);
    return isNaN(d) ? '—' : d.toLocaleDateString('ar-EG', { year: 'numeric', month: 'long', day: 'numeric' });
  }
  function shortDate(iso) {
    var d = new Date(iso);
    return isNaN(d) ? '' : d.toLocaleDateString('ar-EG', { month: 'numeric', day: 'numeric' });
  }
  function width() {
    var el = document.getElementById('ytx-body');
    var w = el ? el.clientWidth : 0;
    if (!w) w = document.getElementById('ytx') ? document.getElementById('ytx').clientWidth - 36 : 700;
    return Math.max(280, Math.round(w));
  }

  function lineChart(pts, w) {
    if (!pts.length) return '<div class="note">مفيش أيام مسجلة.</div>';
    var h = Math.round(Math.min(240, Math.max(170, w * 0.32)));
    var padL = 4, padR = 42, padT = 12, padB = 22;
    var iw = w - padL - padR, ih = h - padT - padB;
    var max = Math.max.apply(null, pts.map(function (p) { return p.v; })) || 1;
    var step = pts.length > 1 ? iw / (pts.length - 1) : iw;
    var co = pts.map(function (p, i) { return [padL + i * step, padT + ih - (p.v / max) * ih]; });
    var d = co.map(function (c, i) { return (i ? 'L' : 'M') + c[0].toFixed(1) + ' ' + c[1].toFixed(1); }).join(' ');
    var area = d + ' L' + (padL + iw).toFixed(1) + ' ' + (padT + ih) + ' L' + padL + ' ' + (padT + ih) + ' Z';
    var grid = '', i, y;
    for (i = 0; i <= 3; i++) {
      y = padT + ih * i / 3;
      grid += '<line x1="' + padL + '" y1="' + y.toFixed(1) + '" x2="' + (padL + iw) + '" y2="' + y.toFixed(1) + '" stroke="rgba(13,30,48,.09)"/>';
      grid += '<text x="' + (w - 2) + '" y="' + (y + 3).toFixed(1) + '" font-size="10" fill="#44617f" text-anchor="end">' + n(Math.round(max * (1 - i / 3))) + '</text>';
    }
    var labels = '', every = Math.ceil(pts.length / (w < 420 ? 4 : 6));
    pts.forEach(function (p, idx) {
      if (idx % every !== 0 && idx !== pts.length - 1) return;
      labels += '<text x="' + co[idx][0].toFixed(1) + '" y="' + (padT + ih + 15) + '" font-size="10" fill="#44617f" text-anchor="middle">' + shortDate(p.d) + '</text>';
    });
    var last = co[co.length - 1];
    return '<svg viewBox="0 0 ' + w + ' ' + h + '" role="img" aria-label="المشاهدات يوم بيوم">' + grid
      + '<path d="' + area + '" fill="rgba(201,162,39,.18)"/>'
      + '<path d="' + d + '" fill="none" stroke="#9c7d1b" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>'
      + '<circle cx="' + last[0].toFixed(1) + '" cy="' + last[1].toFixed(1) + '" r="3.2" fill="#0d1e30"/>' + labels + '</svg>';
  }

  function barChart(items) {
    if (!items.length) return '<div class="note">مفيش فيديوهات.</div>';
    var max = Math.max.apply(null, items.map(function (i) { return i.v; })) || 1;
    return '<div class="bars">' + items.map(function (it) {
      var pct = Math.max(3, Math.round(62 * it.v / max));
      return '<div class="brow"><div class="bt">' + esc(it.label) + '</div>'
        + '<div class="bline"><div class="track" style="width:' + pct + '%"><div class="fill"></div></div>'
        + '<div class="bn">' + n(it.v) + '</div></div></div>';
    }).join('') + '</div>';
  }

  function badge(v) {
    if (v.scheduled) return '<span class="b sched">مجدول</span>';
    if (v.privacy === 'public') return '<span class="b pub">عام</span>';
    if (v.privacy === 'unlisted') return '<span class="b priv">غير مُدرج</span>';
    return '<span class="b priv">خاص</span>';
  }

  var sec = document.createElement('section');
  sec.id = 'ytx';
  sec.innerHTML =
    '<style>' + CSS + '</style>'
    + '<div class="hd"><span class="dot"></span><h2>يوتيوب</h2><span class="tag" id="ytx-tag">سحب مباشر من يوتيوب</span></div>'
    + '<p class="sub" id="ytx-sub">قناة إتقان على يوتيوب</p>'
    + '<div class="msg" id="ytx-msg">جارٍ تحميل البيانات…</div>'
    + '<div id="ytx-body" hidden></div>';

  var PLCSS = ''
    + '#plx{width:100%;background:#fff;border:1px solid rgba(13,30,48,.1);border-radius:22px;padding:18px;margin:18px auto;max-width:1100px;color:#0d1e30;'
    + 'font-family:"Cairo","Segoe UI",system-ui,sans-serif;box-shadow:0 10px 30px rgba(13,30,48,.10);direction:rtl;text-align:right}'
    + '#plx *{box-sizing:border-box}'
    + '#plx h2{margin:0 0 4px;font-size:clamp(18px,3.6vw,22px);font-weight:900}'
    + '#plx .pnote{margin:0 0 14px;font-size:13px;color:#44617f}'
    + '#plx .pgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:12px}'
    + '#plx .pcard{border:1px solid rgba(13,30,48,.12);border-radius:18px;padding:14px;background:#fff}'
    + '#plx .phd{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px}'
    + '#plx .phd b{font-size:15.5px;font-weight:900}'
    + '#plx .phd .st{font-size:11px;font-weight:700;border-radius:999px;padding:3px 9px;background:rgba(68,97,127,.12);color:#44617f;border:1px solid rgba(13,30,48,.1)}'
    + '#plx .pgraph{height:170px;border:1px dashed rgba(13,30,48,.22);border-radius:14px;background:#faf7ef;display:flex;align-items:center;'
    + 'justify-content:center;text-align:center;padding:10px;color:#44617f;font-size:12.5px;line-height:1.7}'
    + '@media(max-width:560px){#plx{padding:13px;border-radius:16px;margin:14px 8px}#plx .pgraph{height:140px}}';

  function mountPlatforms() {
    if (document.getElementById('plx')) return;
    var host = document.getElementById('top') || document.body;
    var p = document.createElement('section');
    p.id = 'plx';
    var names = ['تيك توك', 'إنستجرام', 'فيسبوك'];
    p.innerHTML = '<style>' + PLCSS + '</style>'
      + '<h2>منصات تانية</h2>'
      + '<p class="pnote">كل منصة ليها كارت وجراف لوحده — هيتملى أول ما الأرقام تتوصل.</p>'
      + '<div class="pgrid">' + names.map(function (nm) {
          return '<div class="pcard"><div class="phd"><b>' + nm + '</b><span class="st">لسه مش موصولة</span></div>'
            + '<div class="pgraph"><span>مكان الجراف — هيظهر هنا أول ما ' + nm + ' تتوصل.</span></div></div>';
        }).join('') + '</div>';
    host.appendChild(p);
  }

  function mount() {
    var host = document.getElementById('top') || document.body;
    host.appendChild(sec); load();
  }

  function load() {
    fetch('data/youtube.json?t=' + Date.now(), { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error('http ' + r.status); return r.json(); })
      .then(function (d) { LAST = d; render(); })
      .catch(function () {
        var m = document.getElementById('ytx-msg');
        m.hidden = false;
        m.innerHTML = '<strong>بيانات يوتيوب مش متاحة دلوقتي</strong>مفيش ملف بيانات محدّث أقدر أقراه. الأرقام مش هتظهر غير لما السحب يشتغل تاني — مش هحط أرقام من عندي.';
        var t = document.getElementById('ytx-tag');
        if (t) { t.textContent = 'البيانات مش متاحة'; t.className = 'tag off'; }
      });
  }

  function spark(pts, w, h) {
    if (!pts || !pts.length) return '';
    var max = Math.max.apply(null, pts.map(function (p) { return p.v; })) || 1;
    var step = pts.length > 1 ? w / (pts.length - 1) : w;
    var d = pts.map(function (p, i) { return (i ? 'L' : 'M') + (i * step).toFixed(1) + ' ' + (h - (p.v / max) * h).toFixed(1); }).join(' ');
    return '<svg viewBox="0 0 ' + w + ' ' + h + '" preserveAspectRatio="none" style="width:100%;height:34px;display:block"><path d="' + d + '" fill="none" stroke="#9c7d1b" stroke-width="1.8" stroke-linejoin="round"/></svg>';
  }

  function render() {
    var data = LAST;
    if (!data) return;
    var ch = data.channel || {}, vids = (data.videos || []).slice(), daily = (data.analytics_daily || []).slice();
    document.getElementById('ytx-msg').hidden = true;
    var body = document.getElementById('ytx-body');
    body.hidden = false;

    var stamp = new Date(data.generated_at);
    document.getElementById('ytx-sub').textContent = (ch.title || 'قناة إتقان') + (ch.handle ? ' · ' + ch.handle : '')
      + (isNaN(stamp) ? '' : ' · آخر تحديث ' + stamp.toLocaleString('ar-EG', { hour: '2-digit', minute: '2-digit', day: 'numeric', month: 'long' }));

    var kpis = [
      ['إجمالي المشاهدات', n(ch.views)],
      ['المشتركين', n(ch.subscribers)],
      ['عدد الفيديوهات', n(ch.public_videos)]
    ];
    var daily30 = daily.slice(-30);
    var top = vids.slice().sort(function (a, b) { return b.views - a.views; }).slice(0, 5).map(function (v) {
      return { label: v.title || 'بدون عنوان', v: v.views };
    });
    function newest(list) {
      return list.slice().sort(function (a, b) { return new Date(b.published_at) - new Date(a.published_at); });
    }
    var pub = newest(vids.filter(function (v) { return data.public_only || v.privacy === 'public'; }));
    var hid = newest(vids.filter(function (v) { return !data.public_only && v.privacy !== 'public'; })).slice(0, 5);
    function rowOf(v) {
      return '<tr><td class="title">' + esc(v.title) + '</td><td>' + arDate(v.published_at) + '</td><td class="num">' + n(v.views) + '</td></tr>';
    }
    var rows = pub.slice(0, 5).map(rowOf).join('');
    var rowsHid = hid.map(rowOf).join('');
    var W = width();
    var HEAD = '<thead><tr><th>الفيديو</th><th>تاريخ النشر</th><th>مشاهدات</th></tr></thead>';

    var tiles = [
      { n: 'يوتيوب', on: true, v: n(ch.views), pts: daily30.map(function (d) { return { d: d.date, v: d.views }; }) },
      { n: 'تيك توك' }, { n: 'إنستجرام' }, { n: 'فيسبوك' }
    ].map(function (t) {
      return '<div class="tile"><div class="tn">' + t.n + '</div>'
        + (t.on
          ? '<div class="tv">' + t.v + '</div>' + spark(t.pts, 120, 34)
          : '<div class="toff">لسه مش موصولة</div><div class="tph"></div>')
        + '</div>';
    }).join('');
    body.innerHTML =
      '<div class="tiles">' + tiles + '</div>'
      + '<h3>مشاهدات يوتيوب يوم بيوم</h3>'
      + '<p class="note">' + (daily30.length ? 'آخر ' + daily30.length + ' يوم' : 'مفيش أيام مسجلة') + '</p>'
      + '<div id="ytx-daily">' + lineChart(daily30.map(function (d) { return { d: d.date, v: d.views }; }), W) + '</div>'
      + '<h3>آخر ٥ فيديوهات منشورة</h3>'
      + '<p class="note">الأحدث الأول</p>'
      + (rows
        ? '<div style="overflow-x:auto"><table>' + HEAD + '<tbody>' + rows + '</tbody></table></div>'
        : '<div class="note">مفيش فيديوهات منشورة (عامة) لحد دلوقتي.</div>');

  var rt;
  window.addEventListener('resize', function () {
    clearTimeout(rt);
    rt = setTimeout(render, 250);
  });

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount);
  else mount();
})();
