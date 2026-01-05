<template>
  <div class="row">
    <div class="col-12 text-center mb-4">
      <div class="card">
        <div class="card-body">
          <h2 class="card-title text-center">User Dashboard</h2>
        </div>
      </div>
    </div>
  </div>
  <div v-if="error" class="alert alert-danger text-center mb-4">{{ error }}</div>
  <div v-if="success" class="alert alert-success text-center mb-4">{{ success }}</div>
  <div class="row">
    <div class="col-12 col-md-8 mx-auto mb-4">
      <div class="card">
        <div class="card-body">
          <h3 class="card-title">Available Parking Lots</h3>
          <table class="table table-hover">
            <thead>
              <tr>
                <th>ID</th>
                <th>Name</th>
                <th>Price/Hour</th>
                <th>Address</th>
                <th>Pin Code</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="lot in lots" :key="lot.id">
                <td>{{ lot.id }}</td>
                <td>{{ lot.prime_location_name }}</td>
                <td>₹{{ lot.price_per_hour.toFixed(2) }}</td>
                <td>{{ lot.address }}</td>
                <td>{{ lot.pin_code }}</td>
                <td>
                  <button class="btn btn-sm btn-success" @click="bookSpot(lot.id)">Book Spot</button>
                </td>
              </tr>
              <tr v-if="!lots.length">
                <td colspan="6" class="text-center">No parking lots available</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
  <div class="row">
    <div class="col-12 col-md-8 mx-auto mb-4">
      <div class="card">
        <div class="card-body">
          <h3 class="card-title">Your Reservations</h3>
          <table class="table table-hover">
            <thead>
              <tr>
                <th>ID</th>
                <th>Lot Name</th>
                <th>Spot ID</th>
                <th>Parking Time</th>
                <th>Price/Hour</th>
                <th>Estimated Cost</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in reservations" :key="r.id">
                <td>{{ r.id }}</td>
                <td>{{ r.prime_location_name }}</td>
                <td>{{ r.spot_id }}</td>
                <td>{{ formatDate(r.parking_timestamp) }}</td>
                <td>₹{{ r.price_per_hour.toFixed(2) }}</td>
                <td>₹{{ (r.estimated_total_price || 0).toFixed(2) }}</td>
                <td>{{ r.paid ? 'Paid' : 'Unpaid' }}</td>
                <td>
                  <button v-if="!r.leaving_timestamp" class="btn btn-sm btn-danger" @click="releaseSpot(r.id)">Release</button>
                  <router-link v-if="!r.paid && !r.leaving_timestamp" :to="`/payment/${r.id}`" class="btn btn-sm btn-primary ms-2">Pay</router-link>
                  <span v-if="r.leaving_timestamp">Released at {{ formatDate(r.leaving_timestamp) }}</span>
                </td>
              </tr>
              <tr v-if="!reservations.length">
                <td colspan="8" class="text-center">No active reservations</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
  <div class="row">
    <div class="col-12 col-md-8 mx-auto mb-4">
      <div class="card">
        <div class="card-body">
          <h3 class="card-title">Past Reservations</h3>
          <table v-if="past_reservations.length" class="table table-hover">
            <thead>
              <tr>
                <th>ID</th>
                <th>Lot Name</th>
                <th>Parking Time</th>
                <th>Leaving Time</th>
                <th>Price/Hour</th>
                <th>Total Cost</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in past_reservations" :key="r.id">
                <td>{{ r.id }}</td>
                <td>{{ r.prime_location_name }}</td>
                <td>{{ formatDate(r.parking_timestamp) }}</td>
                <td>{{ formatDate(r.leaving_timestamp) }}</td>
                <td>₹{{ r.price_per_hour.toFixed(2) }}</td>
                <td>₹{{ (r.total_price || 0).toFixed(2) }}</td>
                <td>{{ r.paid ? 'Paid' : 'Unpaid' }}</td>
              </tr>
            </tbody>
          </table>
          <p v-else class="text-center">No past reservations available.</p>
        </div>
      </div>
    </div>
  </div>
  <div class="row">
    <div class="col-12 col-md-8 mx-auto mb-4">
      <div class="card">
        <div class="card-body">
          <h3 class="card-title">Parking Cost Breakdown</h3>
          <table class="table table-hover">
            <thead>
              <tr>
                <th>ID</th>
                <th>Lot Name</th>
                <th>Parking Time</th>
                <th>Leaving Time</th>
                <th>Hours Parked</th>
                <th>Price/Hour</th>
                <th>Total Cost</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in costBreakdown" :key="r.id">
                <td>{{ r.id }}</td>
                <td>{{ r.prime_location_name }}</td>
                <td>{{ formatDate(r.parking_timestamp) }}</td>
                <td>{{ formatDate(r.leaving_timestamp) }}</td>
                <td>{{ r.hours_parked }}</td>
                <td>₹{{ r.price_per_hour.toFixed(2) }}</td>
                <td>₹{{ r.total_price.toFixed(2) }}</td>
              </tr>
              <tr v-if="!costBreakdown.length">
                <td colspan="7" class="text-center">No cost breakdown available</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
  <div class="row">
    <div class="col-12 col-md-8 mx-auto mb-4">
      <div class="card">
        <div class="card-body">
          <h3 class="card-title">Parking Cost Chart</h3>
          <div class="chart-container">
            <canvas id="historyChart" ref="historyChart"></canvas>
            <div id="historyChartMessage" class="text-center mt-3" style="display: none;">No reservations available.</div>
          </div>
        </div>
      </div>
    </div>
  </div>
  <div class="row">
    <div class="col-12 col-md-8 mx-auto mb-4">
      <div class="card">
        <div class="card-body">
          <h3 class="card-title">Export Parking History</h3>
          <button class="btn btn-primary w-100" @click="exportCSV">Export as CSV (via Email)</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios';
import Chart from 'chart.js/auto';
import debounce from 'lodash.debounce';

export default {
  data() {
    return {
      lots: [],
      reservations: [],
      past_reservations: [],
      costBreakdown: [],
      chartData: { labels: [], costs: [] },
      error: '',
      success: '',
      chartInstance: null,
    };
  },
  mounted() {
    this.fetchData();
    this.$eventBus.on('data-updated', this.debounceFetchData);
    // Listen for payment success event (if emitted from payment page)
    this.$eventBus.on('payment-success', this.handlePaymentSuccess);
  },
  beforeUnmount() {
    this.$eventBus.off('data-updated', this.debounceFetchData);
    this.$eventBus.off('payment-success', this.handlePaymentSuccess);
    if (this.chartInstance) {
      this.chartInstance.destroy();
      this.chartInstance = null;
    }
  },
  methods: {
    debounceFetchData: debounce(function () {
      this.fetchData();
    }, 100),
    async fetchData() {
      try {
        const [lotsRes, reservationsRes, pastResRes, chartRes, breakdownRes] = await Promise.all([
          axios.get('http://localhost:5000/api/parking_lots', { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }),
          axios.get('http://localhost:5000/api/reservations/active', { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }),
          axios.get('http://localhost:5000/api/reservations/past', { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }),
          axios.get('http://localhost:5000/api/user_chart', { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }),
          axios.get('http://localhost:5000/api/cost_breakdown', { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } })
        ]);
        console.log('User chart API response:', chartRes.data);
        this.lots = lotsRes.data;
        this.reservations = reservationsRes.data;
        this.past_reservations = pastResRes.data;
        this.chartData = chartRes.data;
        this.costBreakdown = breakdownRes.data;
        this.error = '';
        this.$nextTick(() => {
          this.renderChart();
        });
      } catch (err) {
        this.error = err.response?.data?.error || 'Failed to fetch data';
        console.error('Error fetching data:', err);
        if (err.response?.status === 401 || err.response?.status === 403) {
          this.logout();
        }
      }
    },
    async bookSpot(lotId) {
      try {
        const response = await axios.post(`http://localhost:5000/api/book_spot/${lotId}`, {}, { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } });
        this.success = 'Spot booked successfully';
        await this.fetchData();
        this.$eventBus.emit('data-updated');
        setTimeout(() => { this.success = ''; }, 3000);
        return response.data.reservation_id;
      } catch (err) {
        this.error = err.response?.data?.error || 'Failed to book spot';
        console.error('Error booking spot:', err);
        if (err.response?.status === 401 || err.response?.status === 403) {
          this.logout();
        }
      }
    },
    async releaseSpot(reservationId) {
      if (confirm('Release this spot?')) {
        try {
          await axios.post(`http://localhost:5000/api/release_spot/${reservationId}`, {}, { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } });
          this.success = 'Spot released successfully';
          await this.fetchData();
          this.$eventBus.emit('data-updated');
          setTimeout(() => { this.success = ''; }, 3000);
        } catch (err) {
          this.error = err.response?.data?.error || 'Failed to release spot';
          console.error('Error releasing spot:', err);
          if (err.response?.status === 401 || err.response?.status === 403) {
            this.logout();
          }
          setTimeout(() => { this.error = ''; }, 3000);
        }
      }
    },
    async exportCSV() {
      try {
        const response = await axios.post('http://localhost:5000/api/export_csv_async', {}, {
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        });
        this.success = response.data.message;
        setTimeout(() => { this.success = ''; }, 3000);
      } catch (err) {
        this.error = err.response?.data?.error || 'Failed to queue CSV export';
        console.error('Error queuing CSV export:', err);
        if (err.response?.status === 401 || err.response?.status === 403) {
          this.logout();
        }
        setTimeout(() => { this.error = ''; }, 3000);
      }
    },
    handlePaymentSuccess() {
      this.success = 'Payment processed and spot released successfully';
      this.fetchData();
      this.$eventBus.emit('data-updated');
      setTimeout(() => { this.success = ''; }, 3000);
    },
    formatDate(timestamp) {
      if (!timestamp) return '-';
      return new Date(timestamp).toLocaleString('en-IN', {
        dateStyle: 'medium',
        timeStyle: 'short'
      });
    },
    renderChart() {
      const canvas = this.$refs.historyChart;
      const message = document.getElementById('historyChartMessage');

      if (!canvas || !message) {
        console.error('Canvas (ref: historyChart) or message (#historyChartMessage) element not found');
        return;
      }

      const ctx = canvas.getContext('2d');
      if (!ctx) {
        console.error('Failed to get 2D context for historyChart');
        return;
      }

      if (this.chartInstance) {
        this.chartInstance.destroy();
        this.chartInstance = null;
      }

      if (
        this.chartData &&
        Array.isArray(this.chartData.labels) &&
        Array.isArray(this.chartData.costs) &&
        this.chartData.labels.length > 0 &&
        this.chartData.labels.length === this.chartData.costs.length
      ) {
        console.log('Rendering chart with data:', this.chartData);
        canvas.style.display = 'block';
        message.style.display = 'none';

        this.chartInstance = new Chart(ctx, {
          type: 'bar',
          data: {
            labels: this.chartData.labels,
            datasets: [{
              label: 'Total Parking Cost',
              data: this.chartData.costs,
              backgroundColor: '#4BC0C0',
              borderColor: '#3a9a9a',
              borderWidth: 1
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: true,
            aspectRatio: 2,
            scales: {
              y: {
                beginAtZero: true,
                title: { display: true, text: 'Total Cost (₹)' },
                ticks: { stepSize: 1 }
              },
              x: {
                title: { display: true, text: 'Date' }
              }
            },
            plugins: { legend: { position: 'top' } }
          }
        });
      } else {
        console.warn('Invalid or empty chart data. Showing no-data message.');
        canvas.style.display = 'none';
        message.style.display = 'block';
      }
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
.chart-container {
  position: relative;
  width: 100%;
  height: 300px;
}
canvas#historyChart {
  width: 100% !important;
  height: 300px !important;
  max-height: 300px;
  display: block;
}
</style>