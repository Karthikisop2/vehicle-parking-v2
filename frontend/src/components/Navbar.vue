<template>
  <nav class="navbar navbar-expand-lg navbar-light bg-light">
    <div class="container-fluid">
      <img src="../assets/logo.png" alt="Parking App Logo" style="height: 30px; margin-right: 15px;">
      <router-link class="navbar-brand" to="/">Parking App</router-link>
      <div class="collapse navbar-collapse">
        <ul class="navbar-nav ms-auto">
          <li class="nav-item" v-if="!isAuthenticated">
            <router-link class="nav-link" to="/login">Login</router-link>
          </li>
          <li class="nav-item" v-if="isAuthenticated">
            <span class="nav-link">Welcome, {{ username }}</span>
          </li>
          <li class="nav-item" v-if="isAuthenticated">
            <a class="nav-link" href="#" @click.prevent="logout">Logout</a>
          </li>
          <li class="nav-item" v-if="isAuthenticated && role === 'user'">
            <router-link class="nav-link" to="/user_dashboard">User Dashboard</router-link>
          </li>
          <li class="nav-item" v-if="isAuthenticated && role === 'admin'">
            <router-link class="nav-link" to="/admin_dashboard">Admin Dashboard</router-link>
          </li>
        </ul>
      </div>
    </div>
  </nav>
</template>

<script>
export default {
  data() {
    return {
      isAuthenticated: !!localStorage.getItem('token'),
      username: localStorage.getItem('username') || '',
      role: localStorage.getItem('role') || null
    };
  },
  mounted() {
    this.$eventBus.on('auth-changed', this.updateAuthState);
  },
  beforeUnmount() {
    this.$eventBus.off('auth-changed', this.updateAuthState);
  },
  methods: {
    updateAuthState() {
      this.isAuthenticated = !!localStorage.getItem('token');
      this.username = localStorage.getItem('username') || '';
      this.role = localStorage.getItem('role') || null;
    },
    logout() {
      localStorage.removeItem('token');
      localStorage.removeItem('username');
      localStorage.removeItem('role');
      this.$eventBus.emit('auth-changed');
      this.$router.push('/login');
    }
  }
};
</script>

<style scoped>
@import 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css';
</style>