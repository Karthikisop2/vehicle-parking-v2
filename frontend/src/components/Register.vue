<template>
  <div class="row justify-content-center">
    <div class="col-lg-4 col-md-6 col-sm-8">
      <div class="card mt-4">
        <div class="card-body">
          <h2 class="card-title text-center">Register</h2>
          <div v-if="success" class="alert alert-success mt-3">{{ success }}</div>
          <div v-if="error" class="alert alert-danger mt-3">{{ error }}</div>
          <form @submit.prevent="register">
            <div class="mb-3">
              <label for="username" class="form-label">Username</label>
              <input
                type="text"
                class="form-control"
                id="username"
                v-model="form.username"
                required
                minlength="3"
                maxlength="20"
                pattern="[a-zA-Z0-9]+"
                title="Username must be 3-20 characters, letters and numbers only"
              >
            </div>
            <div class="mb-3">
              <label for="password" class="form-label">Password</label>
              <input
                type="password"
                class="form-control"
                id="password"
                v-model="form.password"
                required
                minlength="6"
                title="Password must be at least 6 characters"
              >
            </div>
            <div class="mb-3">
              <label for="email" class="form-label">Email</label>
              <input
                type="email"
                class="form-control"
                id="email"
                v-model="form.email"
                required
                title="Enter a valid email address"
              >
            </div>
            <div class="mb-3">
              <label for="full_name" class="form-label">Full Name</label>
              <input
                type="text"
                class="form-control"
                id="full_name"
                v-model="form.full_name"
                required
                title="Enter your full name"
              >
            </div>
            <div class="mb-3">
              <label for="captcha" class="form-label">{{ captcha_question }}</label>
              <input
                type="text"
                class="form-control"
                id="captcha"
                v-model="form.captcha"
                required
                pattern="\d+"
                title="Enter a numeric value"
              >
            </div>
            <button type="submit" class="btn btn-primary w-100">Register</button>
          </form>
          <router-link to="/login" class="btn btn-link w-100 mt-3">Already have an account? Login</router-link>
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
      form: { username: '', password: '', email: '', full_name: '', captcha: '', captcha_id: '' },
      captcha_question: '',
      error: '',
      success: ''
    };
  },
  async created() {
    await this.fetchCaptcha();
  },
  methods: {
    async fetchCaptcha() {
      try {
        const response = await axios.get('http://localhost:5000/api/captcha');
        this.captcha_question = response.data.question;
        this.form.captcha_id = response.data.captcha_id;
      } catch (err) {
        this.error = 'Failed to load CAPTCHA';
        console.error('Error fetching CAPTCHA:', err);
      }
    },
    async register() {
      try {
        this.success = '';
        const response = await axios.post('http://localhost:5000/api/register', this.form);
        this.success = 'Registration successful! Redirecting to login...';
        this.error = ''; // Clear error on success
        setTimeout(() => {
          this.$router.push('/login');
        }, 2000);
      } catch (err) {
        this.error = err.response?.data?.error || 'Registration failed';
        console.error('Error registering:', err);
        // Fetch a new CAPTCHA, but don't clear error immediately
        await this.fetchCaptcha();
        // Clear error after 5 seconds to ensure visibility
        setTimeout(() => {
          this.error = '';
        }, 5000);
      }
    }
  }
};
</script>

<style scoped>
@import 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css';
</style>