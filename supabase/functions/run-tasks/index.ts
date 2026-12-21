// Server rejimidagi rejalashtirilgan vazifalar (ixtiyoriy).
// Diqqat: funksiya service-role bilan ishlaydi va foydalanuvchining saqlangan agent kalitlarini o'qiydi.
// Faqat o'zingizning shaxsiy loyihangizga joylang.
import { createClient } from "npm:@supabase/supabase-js@2";

const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);

async function ask(agent: any, model: string, prompt: string): Promise<string> {
  if (agent.kind === "an") {
    const r = await fetch(agent.base + "/messages", {
      method: "POST",
      headers: { "x-api-key": agent.key, "anthropic-version": "2023-06-01", "content-type": "application/json" },
      body: JSON.stringify({ model, max_tokens: 2048, messages: [{ role: "user", content: prompt }] }),
    });
    const j = await r.json();
    return (j.content || []).map((c: any) => c.text || "").join("");
  }
  const url = agent.kind === "free" ? "https://text.pollinations.ai/openai" : agent.base + "/chat/completions";
  const headers: Record<string, string> = { "content-type": "application/json" };
  if (agent.key) headers.authorization = "Bearer " + agent.key;
  const r = await fetch(url, { method: "POST", headers, body: JSON.stringify({ model, messages: [{ role: "user", content: prompt }] }) });
  const j = await r.json();
  return j.choices?.[0]?.message?.content || "";
}

Deno.serve(async () => {
  const { data: rows } = await sb.from("settings").select("user_id,data");
  let ran = 0;
  for (const r of rows || []) {
    const cfg = r.data || {};
    for (const t of cfg.tasks || []) {
      if (!t.on || !t.cloud) continue;
      const ln = new Date(Date.now() + (t.tz || 0) * 60000); // foydalanuvchi mahalliy vaqti (UTC metodlari bilan o'qiladi)
      const day = ln.getUTCDay(), mins = ln.getUTCHours() * 60 + ln.getUTCMinutes();
      const [h, m] = String(t.time || "08:00").split(":").map(Number);
      if (t.days === "weekdays" && (day === 0 || day === 6)) continue;
      if (mins < h * 60 + m || mins > h * 60 + m + 120) continue; // belgilangan vaqtdan keyingi 2 soat ichida
      const today = ln.toISOString().slice(0, 10);
      const { error } = await sb.from("task_runs").insert({ user_id: r.user_id, task_id: t.id, day: today });
      if (error) continue; // bugun allaqachon bajarilgan
      const [aid, ...rest] = String(t.ref || "free|openai").split("|");
      const model = rest.join("|");
      const agent = aid === "free" ? { kind: "free" } : (cfg.agents || []).find((a: any) => a.id === aid);
      if (!agent) continue;
      try {
        const out = await ask(agent, model, t.prompt);
        await sb.from("chats").upsert({
          user_id: r.user_id, id: Date.now() + "-" + t.id, title: "⏰ " + t.name + " · " + today,
          data: [{ role: "user", content: t.prompt }, { role: "assistant", content: out, tag: "⏰ server" }],
          updated_at: new Date().toISOString(),
        }, { onConflict: "user_id,id" });
        ran++;
      } catch (_) {
        await sb.from("task_runs").delete().match({ user_id: r.user_id, task_id: t.id, day: today });
      }
    }
  }
  return new Response(JSON.stringify({ ran }), { headers: { "content-type": "application/json" } });
});
