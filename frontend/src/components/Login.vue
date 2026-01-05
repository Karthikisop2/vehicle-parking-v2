<template>
  <div class="row justify-content-center">
    <div class="col-lg-4 col-md-6 col-sm-8">
      <div class="card">
        <div class="card-body">
          <h2 class="card-title text-center">Login</h2>
          <form @submit.prevent="login">
            <div class="mb-3">
              <label for="username" class="form-label">Username</label>
              <input type="text" class="form-control" id="username" v-model="form.username" required minlength="3" maxlength="20" pattern="[a-zA-Z0-9]+" title="Username must be 3-20 alphanumeric characters">
            </div>
            <div class="mb-3">
              <label for="password" class="form-label">Password</label>
              <input type="password" class="form-control" id="password" v-model="form.password" required minlength="6" title="Password must be at least 6 characters">
            </div>
            <button type="submit" class="btn btn-primary w-100">Login</button>
          </form>
          <div v-if="error" class="alert alert-danger mt-3">{{ error }}</div>
          <router-link to="/register" class="btn btn-link w-100 mt-3">Don't have an account? Register</router-link>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios';

export default {
  data() {
    return {
      form: { username: '', password: '' },
      error: ''
    };
  },
  methods: {
    async login() {
      try {
        const response = await axios.post('http://localhost:5000/api/login', this.form);
        localStorage.setItem('token', response.data.token);
        localStorage.setItem('username', response.data.username);
        localStorage.setItem('role', response.data.role);
        this.$eventBus.emit('auth-changed');
        this.$router.push(response.data.role === 'admin' ? '/admin_dashboard' : '/user_dashboard');
      } catch (err) {
        this.error = err.response?.data?.error || 'Invalid credentials';
      }
    }
  }
};
</script>

<style scoped>
@import 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css';
</style>