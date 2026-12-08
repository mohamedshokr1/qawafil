// منطق الرد: يستقبل نص الرسالة والبيانات ويرجع الرد النصي.
// مستقل عن أي خدمة إرسال، عشان يتختبر ويتنشر على أي منصة.

// المحافظات بتتقرا من البيانات نفسها، مش قايمة مكتوبة بالإيد: أي محافظة فيها
// قوافل منشورة بتظهر، واللي ملهاش قوافل مبتظهرش. لو الداتا زادت محافظات،
// البوت بيلحقها لوحده من غير تعديل كود.
export function governoratesOf(doc) {
  const set = new Set((doc && doc.convoys ? doc.convoys : []).map((c) => c.governorate).filter(Boolean));
  return [...set].sort();
}

// «النهاردة» بتوقيت القاهرة، مش UTC: UTC متأخر/متقدم عن القاهرة ساعتين،
// فقافلة النهاردة كانت بتتحسب فاتت أو جاية غلط.
export const TZ = 'Africa/Cairo';

export function cairoIso(d = new Date()) {
  try {
    return new Intl.DateTimeFormat('en-CA', {
      timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit',
    }).format(d);
  } catch (e) {
    return d.toISOString().slice(0, 10);
  }
}

const MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو',
  'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];

const ALIASES = {
  'الاسماعيلية': 'الإسماعيلية', 'اسماعيلية': 'الإسماعيلية', 'الاسماعيليه': 'الإسماعيلية',
  'بحيرة': 'البحيرة', 'البحيره': 'البحيرة', 'دمنهور': 'البحيرة', 'كفر الدوار': 'البحيرة',
  'شرقية': 'الشرقية', 'الشرقيه': 'الشرقية', 'الزقازيق': 'الشرقية',
  'دقهلية': 'الدقهلية', 'الدقهليه': 'الدقهلية', 'المنصورة': 'الدقهلية', 'المنصوره': 'الدقهلية',
};

export function norm(s) {
  return String(s || '')
    .replace(/[\u064B-\u0652\u0640]/g, '')
    .replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي')
    .replace(/[٠-٩]/g, (d) => String('٠١٢٣٤٥٦٧٨٩'.indexOf(d)))
    .replace(/\s+/g, ' ').trim();
}

function detect(text, govs) {
  const t = norm(text);
  for (const [k, v] of Object.entries(ALIASES)) if (t.includes(norm(k))) return v;
  for (const g of govs) if (t.includes(norm(g))) return g;
  return null;
}

function fmtDate(c) {
  if (!c.date_from) return 'موعد غير مؤكد';
  const a = new Date(c.date_from + 'T00:00:00');
  const b = new Date(c.date_to + 'T00:00:00');
  if (a.getMonth() !== b.getMonth()) {
    return `${a.getDate()} ${MONTHS[a.getMonth()]} و${b.getDate()} ${MONTHS[b.getMonth()]}`;
  }
  const day = a.getDate() === b.getDate() ? `${a.getDate()}` : `${a.getDate()} و${b.getDate()}`;
  return `${day} ${MONTHS[a.getMonth()]}`;
}

function place(c) {
  const bits = [];
  if (c.village) bits.push(`قرية ${c.village}`);
  if (c.facility) bits.push(c.facility);
  if (c.markaz) bits.push(`مركز ${c.markaz}`);
  return bits.join('، ') || c.governorate;
}

function countWord(n) {
  if (n === 1) return 'قافلة واحدة';
  if (n === 2) return 'قافلتان';
  if (n <= 10) return `${n} قوافل`;
  return `${n} قافلة`;
}

export function nearest(convoys, gov, today = new Date(), limit = 3) {
  const t = cairoIso(today);
  return convoys
    .filter((c) => (!gov || c.governorate === gov) && (!c.date_to || c.date_to >= t))
    .sort((a, b) => ((a.date_from || '9999') < (b.date_from || '9999') ? -1 : 1))
    .slice(0, limit);
}

export function formatList(gov, list, last = null) {
  if (!list.length) {
    const lines = [`لا توجد مواعيد معلنة لقوافل في ${gov} حتى الآن.`];
    if (last) {
      lines.push('');
      lines.push(`آخر قافلة معلنة: ${fmtDate(last)} — ${place(last)} (انتهت).`);
      lines.push(`المصدر: ${last.sources[0].url}`);
    }
    lines.push('');
    lines.push('أول ما تنزل خطة الشهر هنضيفها هنا.');
    return lines.join('\n');
  }
  const lines = [`أقرب قوافل في ${gov}:`, ''];
  for (const c of list) {
    lines.push(`• ${fmtDate(c)} — ${place(c)}`);
    lines.push(`  التخصصات: ${c.specialties && c.specialties.length ? c.specialties.join('، ') : 'غير مذكورة في الخبر'}`);
    lines.push('');
  }
  const seen = new Map();
  for (const c of list) for (const s of c.sources) if (!seen.has(s.url)) seen.set(s.url, s.name);
  lines.push('المصادر:');
  for (const [url, name] of seen) lines.push(`- ${name}: ${url}`);
  lines.push('');
  lines.push('الخدمات والكشف بالمجان، ويكفي إحضار البطاقة الشخصية.');
  return lines.join('\n');
}

export function reply(text, doc, today = new Date()) {
  const govs = governoratesOf(doc);
  const gov = detect(text, govs);
  const t = norm(text);
  if (!gov && /كل|جميع|المحافظات/.test(t) && !/قافلة|قوافل/.test(t)) {
    const counts = govs.map((g) => {
      const n = nearest(doc.convoys, g, today, 99).length;
      return `• ${g}: ${n ? countWord(n) + ' قادمة' : 'لا توجد مواعيد معلنة'}`;
    });
    return ['المحافظات المتاحة الآن:', '', ...counts, '', 'أرسل اسم محافظتك وسأرد بأقرب القوافل.'].join('\n');
  }
  if (!gov) {
    return [
      'أرسل اسم محافظتك وسأرد عليك بأقرب القوافل.',
      '',
      `المحافظات المتاحة الآن: ${govs.join('، ')}.`,
      'مثال: الإسماعيلية',
    ].join('\n');
  }
  const past = doc.convoys
    .filter((c) => c.governorate === gov && c.date_to && c.date_to < cairoIso(today))
    .sort((a, b) => (a.date_to < b.date_to ? 1 : -1));
  return formatList(gov, nearest(doc.convoys, gov, today), past[0] || null);
}
