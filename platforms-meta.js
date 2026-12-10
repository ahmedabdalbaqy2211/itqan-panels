/* كارت إنستجرام وكارت فيسبوك — بيقروا data/instagram.json و data/facebook.json
   اللي الـworkflow بيكتبهم من Meta Graph API الرسمي.
   مفيش أي رقم ثابت هنا: لو الملف مش موصول أو ناقص، الكارت بيقول كده بصراحة. */
(function () {
  var nf = new Intl.NumberFormat('ar-EG');
  function n(v) { return nf.format(Number(v) || 0); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }
  function daysAgo(iso) {
    var t = new Date(iso).getTime();
    return isNaN(t) ? null : Math.floor((Date.now() - t) / 864e5);
  }
  function sum(arr, key) {
    return (arr || []).reduce(function (a, x) { return a + (Number(x[key]) || 0); }, 0);
  }
  function lastN(arr, k) { return (arr || []).slice(-k); }
  function prevN(arr, k) { var a = arr || []; return a.slice(Math.max(0, a.length - 2 * k), Math.max(0, a.length - k)); }
  function series(daily, key) {
    return (daily || []).map(function (x) { return Number(x[key]) || 0; });
  }
  function spark(pts) {
    pts = (pts || []).filter(function (v) { return v !== null && v !== undefined; });
    if (pts.length < 2) {
      return '<div class="sparkph" style="margin:11px 0 9px">مفيش منحنى — مفيش بيانات يومية</div>';
    }
    var mx = Math.max.apply(null, pts), mn = Math.min.apply(null, pts), rng = (mx - mn) || 1;
    var w = 100, h = 38, step = w / (pts.length - 1);
    var dpath = pts.map(function (v, i) {
      var x = i * step, y = h - 2 - ((v - mn) / rng) * (h - 6);
      return (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1);
    }).join(' ');
    var area = dpath + ' L' + w + ' ' + h + ' L0 ' + h + ' Z';
    return '<div class="spark"><svg viewBox="0 0 100 38" preserveAspectRatio="none">'
      + '<path d="' + area + '" fill="#e3c26e" opacity="0.10"></path>'
      + '<path d="' + dpath + '" fill="none" stroke="#e3c26e" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"></path>'
      + '</svg></div>';
  }
  function change(cur, prev) {
    if (!prev) return { txt: '—', cls: 'flat', val: null };
    var pct = Math.round((cur - prev) / prev * 100);
    return {
      txt: (pct > 0 ? '+' : (pct < 0 ? '-' : '')) + n(Math.abs(pct)) + '٪',
      cls: pct > 5 ? 'up' : (pct < -5 ? 'down' : 'flat'),
      val: pct
    };
  }
  function whyAr(w) {
    var map = {
      'IG_TOKEN missing': 'توكن إنستجرام لسه ما اتحطش في الأسرار (IG_TOKEN)',
      'META_PAGE_TOKEN missing': 'توكن صفحة فيسبوك لسه ما اتحطش (META_PAGE_TOKEN)',
      'no Instagram business account linked to the Facebook Page': 'الصفحة مش مربوطة بحساب إنستجرام أعمال',
      'no credentials': 'مفيش توكن في الأسرار',
      'page token present but no Page resolved': 'التوكن موجود بس مفيش صفحة اترجعت'
    };
    return map[w] || w;
  }
  function offCard(nm, why) {
    return '<div class="pc off"><div class="top"><span class="nm">' + nm + '</span>'
      + '<span class="chip off">مش موصولة</span></div>'
      + '<div class="offrow"><span>مفيش أرقام رسمية</span></div>'
      + '<div class="sparkph">مفيش منحنى — مفيش بيانات</div>'
      + '<div class="lr"><span class="k do">السبب</span><span class="v">' + esc(whyAr(why || 'مفيش توكن')) + '</span></div>'
      + '</div>';
  }
  function card(nm, chipOn, metrics, sparkPts, best, live, dead, act) {
    return '<div class="pc"><div class="top"><span class="nm">' + nm + '</span>'
      + '<span class="chip ' + (chipOn ? 'on' : 'off') + '">' + (chipOn ? 'موصولة' : 'ناقصة') + '</span></div>'
      + '<div class="mets">' + metrics.map(function (m) {
        return '<div class="met"><span>' + m[0] + '</span><b' + (m[2] ? ' class="sm"' : '') + '>' + m[1] + '</b></div>';
      }).join('') + '</div>'
      + spark(sparkPts)
      + '<div class="best"><span class="lbl">' + best.lbl + '</span><b>' + best.title + '</b>'
      + (best.sub ? '<span class="bviews">' + best.sub + '</span>' : '') + '</div>'
      + '<div class="lr"><span class="k on">شغال</span><span class="v">' + live + '</span></div>'
      + '<div class="lr"><span class="k dead">ميت</span><span class="v">' + dead + '</span></div>'
      + '<div class="lr"><span class="k do">نعمل إيه</span><span class="v">' + act + '</span></div>'
      + '</div>';
  }

  /* ---------------------------------------------------------- إنستجرام */
  function igCard(d) {
    if (!d) return offCard('إنستجرام', 'لسه بيحمّل');
    if (!d.connected) return offCard('إنستجرام', d.reason || 'مفيش توكن');
    var a = d.account || {};
    var daily = d.insights_daily || [];
    var media = (d.media || []).filter(function (m) { return m.timestamp; });
    var reachPts = series(daily, 'reach');
    var l7 = sum(lastN(daily, 7), 'reach');
    var p7 = sum(prevN(daily, 7), 'reach');
    var chg = change(l7, p7);

    var weekMedia = media.filter(function (m) {
      var age = daysAgo(m.timestamp);
      return age !== null && age <= 7;
    });
    var eng7 = weekMedia.reduce(function (acc, m) {
      return acc + (Number(m.likes) || 0) + (Number(m.comments) || 0)
        + (Number(m.saved) || 0) + (Number(m.shares) || 0);
    }, 0);

    var withViews = media.filter(function (m) { return m.views !== null && m.views !== undefined; });
    var pool = withViews.length ? withViews : media;
    var best = pool.slice().sort(function (x, y) {
      return ((y.views || 0) - (x.views || 0)) || ((y.likes || 0) - (x.likes || 0));
    })[0];

    var live, dead, act;
    if (best && best.views) {
      live = 'أعلى منشور جاب <b>' + n(best.views) + '</b> مشاهدة و' + n(best.likes) + ' لايك';
    } else if (best) {
      live = 'أعلى منشور جاب <b>' + n(best.likes) + '</b> لايك';
    } else {
      live = 'الحساب موصول — لسه مفيش منشورات راجعة من الـAPI';
    }
    var newest = media.slice().sort(function (x, y) { return new Date(y.timestamp) - new Date(x.timestamp); })[0];
    var since = newest ? daysAgo(newest.timestamp) : null;
    if (chg.val !== null && chg.val < 0) {
      dead = 'الوصول نازل <b>' + n(Math.abs(chg.val)) + '٪</b> في ٧ أيام (' + n(l7) + ' مقابل ' + n(p7) + ')';
    } else if (since !== null && since > 3) {
      dead = 'مفيش نشر من <b>' + n(since) + '</b> يوم';
    } else if (!media.length) {
      dead = 'مفيش محتوى — مفيش أرقام تتحرك';
    } else {
      dead = 'مفيش حاجة ميتة — الأرقام ثابتة أو طالعة';
    }
    if (since !== null && since > 3) act = 'انشر — آخر بوست من ' + n(since) + ' يوم.';
    else if (best && (best.has_permalink || best.permalink)) act = 'كرر نفس فكرة أعلى منشور، ببوست جديد.';
    else act = 'انشر أول بوست عشان الرقم يبدأ يتحرك.';

    return card('إنستجرام', true, [
      ['المتابعين', n(a.followers)],
      ['وصول ٧ أيام', n(l7)],
      ['تفاعل ٧ أيام', n(eng7)],
      ['التغيير', '<span class="chg ' + chg.cls + '">' + chg.txt + '</span>', true]
    ], reachPts, {
      lbl: 'أحسن منشور',
      title: best ? esc((best.caption || 'منشور بدون كابشن').slice(0, 70)) : '—',
      sub: best ? (n(best.views) + ' مشاهدة · ' + n(best.likes) + ' لايك' + (best.saved ? ' · ' + n(best.saved) + ' حفظ' : '')) : ''
    }, live, dead, act);
  }

  /* ----------------------------------------------------------- فيسبوك */
  function fbCard(d) {
    if (!d) return offCard('فيسبوك', 'لسه بيحمّل');
    if (!d.connected) return offCard('فيسبوك', d.reason || 'مفيش توكن');
    var p = d.page || {};
    var daily = d.insights_daily || [];
    var posts = d.posts || [];
    var videos = d.videos || [];
    var viewPts = series(daily, 'page_media_view');
    var l7 = sum(lastN(daily, 7), 'page_media_view');
    var p7 = sum(prevN(daily, 7), 'page_media_view');
    var chg = change(l7, p7);

    var items = posts.concat(videos.map(function (v) {
      return {
        message: v.title, created_time: v.created_time, views: v.views,
        likes: null, comments: null, shares: null, permalink: v.permalink
      };
    }));
    var best = items.slice().sort(function (x, y) {
      return ((y.views || 0) - (x.views || 0)) || ((y.likes || 0) - (x.likes || 0));
    })[0];
    var weekItems = items.filter(function (i) {
      var age = daysAgo(i.created_time);
      return age !== null && age <= 7;
    });
    var eng7 = weekItems.reduce(function (acc, i) {
      return acc + (Number(i.likes) || 0) + (Number(i.comments) || 0) + (Number(i.shares) || 0);
    }, 0);

    var noInsights = !daily.length;
    var live = best
      ? ('أعلى بوست: ' + (best.views ? '<b>' + n(best.views) + '</b> مشاهدة' : '<b>' + n(best.likes) + '</b> لايك'))
      : 'الصفحة موصولة — لسه مفيش بوستات راجعة';
    var dead = noInsights
      ? 'إحصائيات الصفحة مش متاحة (فيسبوك بيقفلها للصفحات اللي تحت ١٠٠ لايك)'
      : (chg.val !== null && chg.val < 0
        ? 'المشاهدات نازلة <b>' + n(Math.abs(chg.val)) + '٪</b> في ٧ أيام'
        : 'مفيش حاجة ميتة — الأرقام ثابتة أو طالعة');
    var act = noInsights
      ? 'نجيب ١٠٠ لايك للصفحة عشان إحصائياتها تفتح، وننشر ريلز بانتظام.'
      : (best ? 'كرر أعلى بوست بفكرة جديدة.' : 'انشر أول بوست على الصفحة.');

    return card('فيسبوك', true, [
      ['متابعين الصفحة', n(p.followers)],
      ['مشاهدات ٧ أيام', noInsights ? '—' : n(l7)],
      ['تفاعل ٧ أيام', n(eng7)],
      ['التغيير', '<span class="chg ' + chg.cls + '">' + (noInsights ? '—' : chg.txt) + '</span>', true]
    ], viewPts, {
      lbl: 'أحسن بوست',
      title: best ? esc((best.message || 'بوست بدون نص').slice(0, 70)) : '—',
      sub: best ? (best.views ? n(best.views) + ' مشاهدة' : n(best.likes) + ' لايك') : ''
    }, live, dead, act);
  }

  var META = window.META = window.META || {};
  META.ig = null;
  META.fb = null;
  META.igCard = igCard;
  META.fbCard = fbCard;
  META.load = function (done) {
    function get(path) {
      return fetch(path + '?t=' + Date.now(), { cache: 'no-store' })
        .then(function (r) { return r.ok ? r.json() : null; })
        .catch(function () { return null; });
    }
    return Promise.all([get('data/instagram.json'), get('data/facebook.json')])
      .then(function (res) {
        META.ig = res[0];
        META.fb = res[1];
        if (typeof done === 'function') done();
        return res;
      });
  };
})();
