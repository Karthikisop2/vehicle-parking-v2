<template>
  <div id="app">
    <Navbar />
    <div class="container mt-4">
      <router-view />
    </div>
  </div>
</template>

<script>
import Navbar from './src/components/Navbar.vue';

export default {
  components: {
    Navbar,
  },
  methods: {
    updateBodyClass() {
      const route = this.$route.path;
      const body = document.body;
      body.classList.remove('login-bg', 'admin-bg', 'user-bg', 'home-bg');

      if (route === '/login' || route === '/register') {
        body.classList.add('login-bg');
      } else if (route === '/admin_dashboard') {
        body.classList.add('admin-bg');
      } else if (route === '/user_dashboard' || route.startsWith('/payment')) {
        body.classList.add('user-bg');
      } else {
        body.classList.add('home-bg');
      }
    },
  },
  watch: {
    '$route'(to) {
      this.updateBodyClass();
    },
  },
  mounted() {
    this.updateBodyClass();
  },
};
</script>

<style>
@import 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css';
@import './src/assets/style.css';

#app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}
</style>