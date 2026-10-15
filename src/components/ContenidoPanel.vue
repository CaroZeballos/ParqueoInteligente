
<script setup>
defineProps({
  titulo: {
    type: String,
    required: true,
  },
  descripcion: {
    type: String,
    required: true,
  },
})
</script>

<template>
  <section>
    <p class="text-sm font-medium text-[#8C6B73]">
      ParkIoT / Panel
    </p>

    <h1 class="mt-2 text-3xl font-semibold text-[#29282B]">
      {{ titulo }}
    </h1>

    <p class="mt-2 text-sm text-stone-500">
      {{ descripcion }}
    </p>

    <div class="mt-7 rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
      <slot />
    </div>
  </section>
</template>
