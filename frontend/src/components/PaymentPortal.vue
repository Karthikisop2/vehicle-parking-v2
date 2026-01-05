<template>
  <div class="row justify-content-center">
    <div class="col-lg-6 col-md-8 col-sm-10">
      <div class="card mt-4">
        <div class="card-body">
          <h2 class="card-title text-center">Payment Portal</h2>
          <div v-if="success" class="alert alert-success mt-3">{{ success }}</div>
          <div v-if="error" class="alert alert-danger mt-3">{{ error }}</div>
          <form @submit.prevent="makePayment">
            <div class="mb-3">
              <label for="reservation" class="form-label">Select Reservation</label>
              <select class="form-control" id="reservation" v-model="form.reservation_id" required @change="updateAmount">
                <option value="">Select a reservation</option>
                <option v-for="r in unpaidReservations" :key="r.id" :value="r.id">
                  {{ r.prime_location_name }} - ₹{{ (r.estimated_total_price || 0).toFixed(2) }} (ID: {{ r.id }})
                </option>
              </select>
            </div>
            <div class="mb-3">
              <label for="card_number" class="form-label">Card Number</label>
              <input
                type="text"
                class="form-control"
                id="card_number"
                v-model="form.card_number"
                required
                pattern="\d{16}"
                title="Card number must be 16 digits"
              >
            </div>
            <div class="row">
              <div class="col-md-6 mb-3">
                <label for="expiry" class="form-label">Expiry Date</label>
                <input
                  type="text"
                  class="form-control"
                  id="expiry"
                  v-model="form.expiry"
                  required
                  pattern="\d{2}/\d{2}"
                  title="Format: MM/YY"
                >
              </div>
              <div class="col-md-6 mb-3">
                <label for="cvv" class="form-label">CVV</label>
                <input
                  type="text"
                  class="form-control"
                  id="cvv"
                  v-model="form.cvv"
                  required
                  pattern="\d{3}"
                  title="CVV must be 3 digits"
                >
              </div>
            </div>
            <div class="mb-3">
              <label for="amount" class="form-label">Amount (₹)</label>
              <input
                type="number"
                step="0.01"
                class="form-control"
                id="amount"
                v-model.number="form.amount"
                required
                min="0"
                readonly
              >
            </div>
            <button type="submit" class="btn btn-primary w-100">Pay Now</button>
          </form>
          <router-link to="/user_dashboard" class="btn btn-link w-100 mt-3">Back to Dashboard</router-link>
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
      form: { reservation_id: '', card_number: '', expiry: '', cvv: '', amount: 0 },
      unpaidReservations: [],
      error: '',
      success: ''
    };
  },
  async mounted() {
    await this.fetchUnpaidReservations();
    const reservationId = this.$route.params.reservationId;
    if (reservationId && this.unpaidReservations.some(r => r.id === parseInt(reservationId))) {
      this.form.reservation_id = reservationId;
      await this.updateAmount();
    } else if (reservationId) {
      this.error = 'Invalid or non-existent reservation ID';
      setTimeout(() => {
        this.$router.push('/user_dashboard');
      }, 2000);
    }
  },
  methods: {
    async fetchUnpaidReservations() {
      try {
        const response = await axios.get('http://localhost:5000/api/reservations/active', {
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        });
        this.unpaidReservations = response.data.filter(r => !r.paid && !r.leaving_timestamp);
        this.error = '';
      } catch (err) {
        this.error = err.response?.data?.error || 'Failed to fetch reservations';
        console.error('Error fetching reservations:', err);
        if (err.response?.status === 401 || err.response?.status === 403) {
          this.logout();
        }
      }
    },
    async updateAmount() {
      if (this.form.reservation_id) {
        const reservation = this.unpaidReservations.find(r => r.id === parseInt(this.form.reservation_id));
        if (reservation) {
          this.form.amount = reservation.estimated_total_price || 0;
        } else {
          this.form.amount = 0;
        }
      } else {
        this.form.amount = 0;
      }
    },
    async makePayment() {
      try {
        await axios.post('http://localhost:5000/api/pay', {
          reservation_id: this.form.reservation_id,
          amount: this.form.amount
        }, {
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        });
        this.success = 'Payment processed successfully';
        this.form = { reservation_id: '', card_number: '', expiry: '', cvv: '', amount: 0 };
        await this.fetchUnpaidReservations();
        this.$eventBus.emit('data-updated');
        setTimeout(() => {
          this.success = '';
          this.$router.push('/user_dashboard');
        }, 2000);
      } catch (err) {
        this.error = err.response?.data?.error || 'Payment failed';
        console.error('Error processing payment:', err);
        if (err.response?.status === 401 || err.response?.status === 403) {
          this.logout();
        }
      }
    },
    formatDate(timestamp) {
      if (!timestamp) return '-';
      return new Date(timestamp).toLocaleString('en-IN', {
        dateStyle: 'medium',
        timeStyle: 'short'
      });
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