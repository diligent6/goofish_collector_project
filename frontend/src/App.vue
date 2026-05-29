<template>
  <v-app>
    <router-view />
  </v-app>
</template>

<script setup>
</script>

<style>
html, body {
  margin: 0;
  padding: 0;
  height: 100%;
  overflow: hidden;
}

#app {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.v-main {
  flex: 1;
  overflow: hidden;
}

.v-container {
  height: 100%;
  overflow: hidden;
}
</style>
