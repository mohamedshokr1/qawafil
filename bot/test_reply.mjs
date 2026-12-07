// اختبار محلي لمنطق البوت: بيطبع المحادثة كاملة.
import { readFileSync } from 'node:fs';
import { reply } from './reply.js';

const doc = JSON.parse(readFileSync('../data/convoys.json', 'utf8'));
const today = new Date('2026-12-08T09:00:00Z');
const msgs = [
  'السلام عليكم',
  'ابعت محافظتك',
  'عايز قوافل في الإسماعيلية',
  'البحيرة',
  'الشرقية؟',
  'الدقهلية',
  'كل المحافظات',
];

for (const m of msgs) {
  console.log('══ المستخدم: ' + m);
  console.log(reply(m, doc, today));
  console.log();
}
