// Cloudflare Worker: استقبال رسائل واتساب (Meta Cloud API) والرد بأقرب القوافل.
// المتغيرات المطلوبة: WHATSAPP_TOKEN, PHONE_NUMBER_ID, VERIFY_TOKEN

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
      let body;
      try {
        body = await request.json();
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
