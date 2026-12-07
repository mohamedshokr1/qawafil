// يبني bot/data.mjs من data/convoys.json عشان الـ Worker يشتغل بدون قراءة ملفات.
import { readFileSync, writeFileSync } from 'node:fs';
const doc = JSON.parse(readFileSync('../data/convoys.json', 'utf8'));
writeFileSync('./data.mjs', 'export default ' + JSON.stringify(doc) + ';\n', 'utf8');
console.log('data.mjs:', doc.count, 'قافلة');
