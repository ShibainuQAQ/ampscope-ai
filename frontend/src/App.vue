<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <div class="app-container">
    <header class="top-nav">
      <div class="brand">
        <span class="brand-title">AmpScope AI</span>
        <span class="brand-sub">放大电路波形交互式诊断工作台</span>
      </div>
      <nav class="nav-links">
        <RouterLink to="/" class="nav-link">诊断工作台</RouterLink>
        <RouterLink to="/history" class="nav-link">历史回溯</RouterLink>
      </nav>
    </header>
    <main class="main-content">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
.app-container {
  min-height: 100vh;
  background: #020617;
  color: #f8fafc;
}
.top-nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.85rem 1.5rem;
  background: #0f172a;
  border-bottom: 1px solid #1e293b;
}
.brand {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
}
.brand-title {
  font-size: 1.2rem;
  font-weight: 700;
  color: #38bdf8;
}
.brand-sub {
  font-size: 0.85rem;
  color: #94a3b8;
}
.nav-links {
  display: flex;
  gap: 1rem;
}
.nav-link {
  color: #cbd5e1;
  text-decoration: none;
  padding: 0.35rem 0.75rem;
  border-radius: 6px;
  font-size: 0.9rem;
}
.nav-link.router-link-active {
  background: #1e293b;
  color: #38bdf8;
}
.main-content {
  padding: 1.25rem 1.5rem;
}
</style>
