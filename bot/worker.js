// Cloudflare Worker: استقبال رسائل واتساب (Meta Cloud API) والرد بأقرب القوافل.
// المتغيرات المطلوبة: WHATSAPP_TOKEN, PHONE_NUMBER_ID, VERIFY_TOKEN, WHATSAPP_APP_SECRET

import { reply } from './reply.js';
import DATA from './data.mjs';

const GRAPH = 'https://graph.facebook.com/v20.0';

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (request.method === 'GET' && url.pathname === '/') {
      return json({ ok: true, service: 'qawafil-bot', convoys: DATA.count, updated: DATA.generated_at });
    }

    if (request.method === 'GET' && url.pathname === '/webhook') {
      const mode = url.searchParams.get('hub.mode');
      const token = url.searchParams.get('hub.verify_token');
      const challenge = url.searchParams.get('hub.challenge');
      if (mode === 'subscribe' && token === env.VERIFY_TOKEN) {
        return new Response(challenge || '', { status: 200 });
      }
      return new Response('forbidden', { status: 403 });
    }

    if (request.method === 'POST' && url.pathname === '/webhook') {
      // ميتا بتبعت توقيع HMAC على البودي الخام في X-Hub-Signature-256. من غير
      // التحقق ده، أي حد يعرف لينك الـ webhook يقدر يبعت رسائل «من عند ميتا»
      // ويخلي البوت يرد على أرقام مش بتاعته. التحقق الأول، وبعدين نقرا الرسائل.
      const raw = await request.text();
      const sigOk = await verifySignature(raw, request.headers.get('x-hub-signature-256'),
                                          env.WHATSAPP_APP_SECRET);
      if (!sigOk) {
        console.error('webhook: توقيع غلط أو السر مش متظبط — الطلب اترفض');
        return new Response('forbidden', { status: 403 });
      }
      let body;
      try {
        body = JSON.parse(raw);
      } catch (e) {
        return new Response('bad json', { status: 400 });
      }
      const messages = collectMessages(body);
      for (const m of messages) {
        if (!m.from || !m.text) continue;
        const text = reply(m.text, DATA, new Date());
        await send(env, m.from, text);
      }
      // لازم نرد 200 بسرعة حتى لو فيه رسائل مش مفهومة
      return new Response('ok', { status: 200 });
    }

    return new Response('not found', { status: 404 });
  },
};

// HMAC-SHA256 على البودي الخام بمفتاح سر التطبيق، ومقارنة بوقت ثابت.
async function verifySignature(raw, header, secret) {
  if (!secret || !header) return false;   // مفيش سر = مفيش قبول، مش تجاوز
  const given = String(header).trim().toLowerCase();
  if (!given.startsWith('sha256=')) return false;
  const expected = given.slice('sha256='.length);
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey('raw', enc.encode(secret),
    { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const mac = await crypto.subtle.sign('HMAC', key, enc.encode(raw));
  const hex = [...new Uint8Array(mac)].map((b) => b.toString(16).padStart(2, '0')).join('');
  if (hex.length !== expected.length) return false;
  let diff = 0;
  for (let i = 0; i < hex.length; i++) diff |= hex.charCodeAt(i) ^ expected.charCodeAt(i);
  return diff === 0;
}

function json(obj) {
  return new Response(JSON.stringify(obj), { headers: { 'content-type': 'application/json; charset=utf-8' } });
}

function collectMessages(body) {
  const out = [];
  const entries = (body && body.entry) || [];
  for (const entry of entries) {
    for (const change of entry.changes || []) {
      const value = change.value || {};
      for (const msg of value.messages || []) {
        const text = msg.text && msg.text.body;
        if (text) out.push({ from: msg.from, text });
      }
    }
  }
  return out;
}

async function send(env, to, text) {
  if (!env.WHATSAPP_TOKEN || !env.PHONE_NUMBER_ID) return;
  const res = await fetch(`${GRAPH}/${env.PHONE_NUMBER_ID}/messages`, {
    method: 'POST',
    headers: {
      authorization: `Bearer ${env.WHATSAPP_TOKEN}`,
      'content-type': 'application/json',
    },
    body: JSON.stringify({
      messaging_product: 'whatsapp',
      to,
      type: 'text',
      text: { preview_url: true, body: text.slice(0, 4096) },
    }),
  });
  if (!res.ok) {
    console.error('send failed', res.status);
  }
}
