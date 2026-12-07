// يخدم الصفحة كملفات ثابتة على workers.dev (بدل Pages).
export default {
  async fetch(request, env) {
    return env.ASSETS.fetch(request);
  },
};
