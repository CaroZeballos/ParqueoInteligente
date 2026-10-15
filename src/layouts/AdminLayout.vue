
<script setup>
import Sidebar from '../components/Sidebar.vue'
import Navbar from '../components/Navbar.vue'
</script>

<template>
  <div class="flex min-h-screen bg-[#F6F3F0]">
    <Sidebar rol="administrador" />

    <div class="min-w-0 flex-1">
      <Navbar />

      <main class="p-6 md:p-8">
        <RouterView />
      </main>
    </div>
  </div>
</template>
