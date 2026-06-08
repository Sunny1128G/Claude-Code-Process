// --- 文章数据（可自由增删修改）---
const posts = [
  {
    date: "2026-06-05",
    title: "用 100 行代码写一个静态博客",
    excerpt: "不需要任何框架，纯 HTML/CSS/JS 也能做出一个干净优雅的博客。",
    tag: "前端",
  },
  {
    date: "2026-05-28",
    title: "我在 CMU 的第一个学期",
    excerpt: "关于课程、项目和那些熬夜 debug 的夜晚的一些碎碎念。",
    tag: "生活",
  },
  {
    date: "2026-05-12",
    title: "理解 Transformer 的注意力机制",
    excerpt: "从 Q、K、V 到 self-attention，用直觉的方式重新推导一遍。",
    tag: "机器学习",
  },
  {
    date: "2026-04-30",
    title: "我常用的命令行工具清单",
    excerpt: "ripgrep、fzf、bat、zoxide…… 让终端体验提升一个档次。",
    tag: "工具",
  },
  {
    date: "2026-04-18",
    title: "关于「简单」的一点思考",
    excerpt: "为什么把东西做简单，往往比把它做复杂要难得多。",
    tag: "随笔",
  },
  {
    date: "2026-04-02",
    title: "从零搭建一个个人知识库",
    excerpt: "把零散的笔记沉淀成可检索、可复用的第二大脑。",
    tag: "效率",
  },
];

// --- 渲染文章列表 ---
const grid = document.getElementById("post-grid");
grid.innerHTML = posts
  .map(
    (p) => `
    <article class="post-card">
      <span class="post-date">${p.date}</span>
      <h3>${p.title}</h3>
      <p>${p.excerpt}</p>
      <span class="post-tag">${p.tag}</span>
    </article>`
  )
  .join("");

// --- 年份 ---
document.getElementById("year").textContent = "2026";

// --- 主题切换（带本地存储）---
const toggle = document.getElementById("theme-toggle");
const root = document.documentElement;

const saved = localStorage.getItem("theme");
if (saved) {
  root.setAttribute("data-theme", saved);
  toggle.textContent = saved === "dark" ? "☀️" : "🌙";
}

toggle.addEventListener("click", () => {
  const isDark = root.getAttribute("data-theme") === "dark";
  const next = isDark ? "light" : "dark";
  root.setAttribute("data-theme", next);
  toggle.textContent = next === "dark" ? "☀️" : "🌙";
  localStorage.setItem("theme", next);
});
