```vue
<template>
  <div class="row">
    <div class="col-12 text-center mb-4">
      <div class="card">
        <div class="card-body">
          <h2 class="card-title text-center">Admin Dashboard</h2>
        </div>
      </div>
    </div>
  </div>
  <div v-if="error" class="alert alert-danger text-center mb-4">{{ error }}</div>
  <div v-if="success" class="alert alert-success text-center mb-4">{{ success }}</div>
  <div class="row">
    <div class="col-lg-8">
      <div class="card mb-4">
        <div class="card-body">
          <h3 class="card-title">Parking Lots</h3>
          <table class="table table-hover">
            <thead>
              <tr>
                <th>ID</th>
                <th>Name</th>
                <th>Price/Hour</th>
                <th>Address</th>
                <th>Pin Code</th>
                <th>Max Spots</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="lot in parkingLots" :key="lot.id">
                <td>{{ lot.id }}</td>
                <td>{{ lot.prime_location_name }}</td>
                <td>₹{{ lot.price_per_hour.toFixed(2) }}</td>
                <td>{{ lot.address }}</td>
                <td>{{ lot.pin_code }}</td>
                <td>{{ lot.maximum_number_of_spots }}</td>
                <td>
                  <button class="btn btn-sm btn-warning me-2" @click="openEditModal(lot.id)">Edit</button>
                  <button class="btn btn-sm btn-danger" @click="deleteLot(lot.id)">Delete</button>
                </td>
              </tr>
              <tr v-if="!parkingLots.length">
                <td colspan="7" class="text-center">No parking lots available</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
      <div class="card mb-4">
        <div class="card-body">
          <h3 class="card-title">Parking Spots</h3>
          <form @submit.prevent="fetchSpots" class="mb-3">
            <div class="row">
              <div class="col-md-6 mb-3">
                <label for="status" class="form-label">Status</label>
                <select class="form-control" id="status" v-model="spotFilter.status">
                  <option value="">All</option>
                  <option value="A">Available</option>
                  <option value="O">Occupied</option>
                </select>
              </div>
              <div class="col-md-6 mb-3">
                <label for="lot_id" class="form-label">Lot ID</label>
                <input type="number" class="form-control" id="lot_id" v-model.number="spotFilter.lot_id" min="1">
              </div>
            </div>
            <button type="submit" class="btn btn-primary w-100">Search</button>
          </form>
          <table class="table table-hover">
            <thead>
              <tr>
                <th>ID</th>
                <th>Lot ID</th>
                <th>Status</th>
                <th>User ID</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="spot in parkingSpots" :key="spot.id">
                <td>{{ spot.id }}</td>
                <td>{{ spot.lot_id }}</td>
                <td>{{ spot.status === 'O' ? 'Occupied' : 'Available' }}</td>
                <td>{{ spot.user_id || '-' }}</td>
              </tr>
              <tr v-if="!parkingSpots.length">
                <td colspan="4" class="text-center">No spots found</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
<div class="card">
  <div class="card-body">
    <h3 class="card-title">Parking Cost Breakdown</h3>
    <table class="table table-hover">
      <thead>
        <tr>
          <th>ID</th>
          <th>User ID</th> <!-- Added User ID column -->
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
          <td>{{ r.user_id || '-' }}</td> <!-- Display User ID or '-' if not present -->
          <td>{{ r.prime_location_name }}</td>
          <td>{{ formatDate(r.parking_timestamp) }}</td>
          <td>{{ formatDate(r.leaving_timestamp) }}</td>
          <td>{{ r.hours_parked }}</td>
          <td>₹{{ r.price_per_hour.toFixed(2) }}</td>
          <td>₹{{ r.total_price.toFixed(2) }}</td>
        </tr>
        <tr v-if="!costBreakdown.length">
          <td colspan="8" class="text-center">No cost breakdown available</td> <!-- Updated colspan to 8 -->
        </tr>
      </tbody>
    </table>
  </div>
</div>
    </div>
    <div class="col-lg-4">
      <div class="card mb-4">
        <div class="card-body">
          <h3 class="card-title">Create Parking Lot</h3>
          <form @submit.prevent="createParkingLot">
            <div class="mb-3">
              <label for="name" class="form-label">Location Name</label>
              <input type="text" class="form-control" id="name" v-model="form.name" required>
            </div>
            <div class="mb-3">
              <label for="price_per_hour" class="form-label">Price/Hour (₹)</label>
              <input type="number" step="0.01" class="form-control" id="price_per_hour" v-model.number="form.price_per_hour" required min="0">
            </div>
            <div class="mb-3">
              <label for="address" class="form-label">Address</label>
              <input type="text" class="form-control" id="address" v-model="form.address" required>
            </div>
            <div class="mb-3">
              <label for="pin_code" class="form-label">Pin Code</label>
              <input type="text" class="form-control" id="pin_code" v-model="form.pin_code" required pattern="\d{6}" title="Pin code must be 6 digits">
            </div>
            <div class="mb-3">
              <label for="max_spots" class="form-label">Max Spots</label>
              <input type="number" class="form-control" id="max_spots" v-model.number="form.max_spots" required min="1">
            </div>
            <button type="submit" class="btn btn-primary w-100">Create Lot</button>
          </form>
        </div>
      </div>
      <div class="card mb-4">
        <div class="card-body">
          <h3 class="card-title">Registered Users</h3>
          <table class="table table-hover mb-0">
            <thead>
              <tr>
                <th>ID</th>
                <th>Username</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="user in users" :key="user.id">
                <td>{{ user.id }}</td>
                <td>{{ user.username }}</td>
              </tr>
              <tr v-if="!users.length">
                <td colspan="2" class="text-center">No users found</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
      <div class="card mb-4">
        <div class="card-body">
          <h3 class="card-title">Send Daily Reminders</h3>
          <button class="btn btn-primary w-100" @click="sendDailyReminders">Send Reminders</button>
        </div>
      </div>
      <div class="card">
        <div class="card-body">
          <h3 class="card-title">Summary Chart</h3>
          <div class="chart-container">
            <canvas id="summaryChart" ref="summaryChart"></canvas>
            <div id="summaryChartMessage" class="text-center mt-3" style="display: none;">No data available.</div>
          </div>
        </div>
      </div>
    </div>
  </div>
  <div v-for="lot in parkingLots" :key="lot.id" class="modal fade" :id="`editModal${lot.id}`" tabindex="-1">
    <div class="modal-dialog">
      <div class="modal-content">
        <div class="modal-header">
          <h5 class="modal-title">Edit Parking Lot</h5>
          <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
        </div>
        <div class="modal-body">
          <form @submit.prevent="updateParkingLot(lot.id)">
            <div class="mb-3">
              <label :for="`name${lot.id}`" class="form-label">Location Name</label>
              <input type="text" class="form-control" :id="`name${lot.id}`" v-model="editForm[lot.id].name" required>
            </div>
            <div class="mb-3">
              <label :for="`price_per_hour${lot.id}`" class="form-label">Price/Hour (₹)</label>
              <input type="number" step="0.01" class="form-control" :id="`price_per_hour${lot.id}`" v-model.number="editForm[lot.id].price_per_hour" required min="0">
            </div>
            <div class="mb-3">
              <label :for="`address${lot.id}`" class="form-label">Address</label>
              <input type="text" class="form-control" :id="`address${lot.id}`" v-model="editForm[lot.id].address" required>
            </div>
            <div class="mb-3">
              <label :for="`pin_code${lot.id}`" class="form-label">Pin Code</label>
              <input type="text" class="form-control" :id="`pin_code${lot.id}`" v-model="editForm[lot.id].pin_code" required pattern="\d{6}" title="Pin code must be 6 digits">
            </div>
            <div class="mb-3">
              <label :for="`max_spots${lot.id}`" class="form-label">Max Spots</label>
              <input type="number" class="form-control" :id="`max_spots${lot.id}`" v-model.number="editForm[lot.id].max_spots" required min="1">
            </div>
            <button type="submit" class="btn btn-primary">Save Changes</button>
          </form>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios';
import Chart from 'chart.js/auto';
import { Modal } from 'bootstrap';
import debounce from 'lodash.debounce';

export default {
  data() {
    return {
      parkingLots: [],
      parkingSpots: [],
      users: [],
      costBreakdown: [],
      summary: { labels: [], total_spots: [], occupied_spots: [] },
      form: {
        name: '',
        price_per_hour: 0,
        address: '',
        pin_code: '',
        max_spots: 1
      },
      editForm: {},
      spotFilter: { status: '', lot_id: '' },
      error: '',
      success: '',
      chartInstance: null
    };
  },
  async mounted() {
    await this.fetchData();
    this.initializeEditForms();
    this.renderChart();
    this.$eventBus.on('data-updated', this.debounceFetchData);
  },
  beforeUnmount() {
    this.$eventBus.off('data-updated', this.debounceFetchData);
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
        const [lotsRes, usersRes, spotsRes, summaryRes, breakdownRes] = await Promise.all([
          axios.get('http://localhost:5000/api/parking_lots', { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }),
          axios.get('http://localhost:5000/api/users', { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }),
          axios.get('http://localhost:5000/api/parking_spots', { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }),
          axios.get('http://localhost:5000/api/summary', { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }),
          axios.get('http://localhost:5000/api/cost_breakdown', { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } })
        ]);
        this.parkingLots = lotsRes.data;
        this.users = usersRes.data;
        this.parkingSpots = spotsRes.data;
        this.summary = summaryRes.data;
        this.costBreakdown = breakdownRes.data;
        this.error = '';
        this.initializeEditForms();
        this.renderChart();
      } catch (err) {
        this.error = err.response?.data?.error || 'Failed to fetch data';
        console.error('Error fetching data:', err);
        if (err.response?.status === 401 || err.response?.status === 403) {
          this.logout();
        }
      }
    },
    async fetchSpots() {
      try {
        const params = {};
        if (this.spotFilter.status) params.status = this.spotFilter.status;
        if (this.spotFilter.lot_id && !isNaN(this.spotFilter.lot_id) && this.spotFilter.lot_id > 0) {
          params.lot_id = this.spotFilter.lot_id;
        }
        this.parkingSpots = [];
        const response = await axios.get('http://localhost:5000/api/parking_spots', {
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
          params
        });
        this.parkingSpots = response.data;
        this.error = '';
      } catch (err) {
        this.error = err.response?.data?.error || 'Failed to fetch spots';
        console.error('Error fetching spots:', err);
        if (err.response?.status === 401 || err.response?.status === 403) {
          this.logout();
        }
      }
    },
    async createParkingLot() {
      try {
        await axios.post('http://localhost:5000/api/parking_lots', {
          name: this.form.name,
          price_per_hour: this.form.price_per_hour,
          address: this.form.address,
          pin_code: this.form.pin_code,
          max_spots: this.form.max_spots
        }, {
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        });
        this.form = { name: '', price_per_hour: 0, address: '', pin_code: '', max_spots: 1 };
        this.success = 'Parking lot created successfully';
        await Promise.all([this.fetchData(), this.fetchSpots()]);
        this.$eventBus.emit('data-updated');
        setTimeout(() => { this.success = ''; }, 3000);
      } catch (err) {
        this.error = err.response?.data?.error || 'Failed to create parking lot';
        console.error('Error creating parking lot:', err);
        if (err.response?.status === 401 || err.response?.status === 403) {
          this.logout();
        }
      }
    },
    async updateParkingLot(lotId) {
      try {
        const data = {
          prime_location_name: this.editForm[lotId].name,
          price_per_hour: this.editForm[lotId].price_per_hour,
          address: this.editForm[lotId].address,
          pin_code: this.editForm[lotId].pin_code,
          maximum_number_of_spots: this.editForm[lotId].max_spots
        };
        await axios.put(`http://localhost:5000/api/parking_lots/${lotId}`, data, {
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        });
        this.success = 'Parking lot updated successfully';
        await Promise.all([this.fetchData(), this.fetchSpots()]);
        this.$eventBus.emit('data-updated');
        setTimeout(() => { this.success = ''; }, 3000);
        const modalElement = document.getElementById(`editModal${lotId}`);
        if (modalElement) {
          const modalInstance = Modal.getInstance(modalElement) || new Modal(modalElement);
          modalInstance.hide();
        }
        document.body.classList.remove('modal-open');
        document.body.style.overflow = '';
        document.body.style.paddingRight = '';
        const backdrop = document.querySelector('.modal-backdrop');
        if (backdrop) {
          backdrop.remove();
        }
      } catch (err) {
        this.error = err.response?.data?.error || 'Failed to update parking lot';
        console.error('Error updating parking lot:', err);
        if (err.response?.status === 401 || err.response?.status === 403) {
          this.logout();
        }
      }
    },
    openEditModal(lotId) {
      const modal = new Modal(document.getElementById(`editModal${lotId}`));
      modal.show();
    },
    async deleteLot(lotId) {
      if (confirm('Are you sure you want to delete this parking lot?')) {
        try {
          await axios.delete(`http://localhost:5000/api/parking_lots/${lotId}`, {
            headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
          });
          this.success = 'Parking lot deleted successfully';
          await Promise.all([this.fetchData(), this.fetchSpots()]);
          this.$eventBus.emit('data-updated');
          setTimeout(() => { this.success = ''; }, 3000);
        } catch (err) {
          this.error = err.response?.data?.error || 'Failed to delete parking lot';
          console.error('Error deleting parking lot:', err);
          if (err.response?.status === 401 || err.response?.status === 403) {
            this.logout();
          }
        }
      }
    },
    async sendDailyReminders() {
      if (confirm('Send daily reminders to all users?')) {
        console.log('Initiating daily reminders request to /api/send_daily_reminder');
        try {
          const response = await axios.post('http://localhost:5000/api/send_daily_reminder', {}, {
            headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
          });
          console.log('Daily reminders request successful:', response.data);
          this.success = 'Daily reminders queued successfully';
          setTimeout(() => { this.success = ''; }, 3000);
        } catch (err) {
          const errorMessage = err.response?.data?.error || 'Failed to send reminders';
          console.error('Error sending daily reminders:', {
            message: errorMessage,
            status: err.response?.status,
            error: err
          });
          this.error = errorMessage;
          if (err.response?.status === 401 || err.response?.status === 403) {
            console.log('Unauthorized or forbidden access, logging out');
            this.logout();
          }
        }
      } else {
        console.log('Daily reminders request cancelled by user');
      }
    },
    initializeEditForms() {
      this.editForm = {};
      this.parkingLots.forEach(lot => {
        this.editForm[lot.id] = {
          name: lot.prime_location_name,
          price_per_hour: lot.price_per_hour,
          address: lot.address,
          pin_code: lot.pin_code,
          max_spots: lot.maximum_number_of_spots
        };
      });
    },
    renderChart: debounce(function () {
      const canvas = this.$refs.summaryChart;
      const message = document.getElementById('summaryChartMessage');

      if (!canvas || !message) {
        console.error('Canvas (ref: summaryChart) or message (#summaryChartMessage) element not found');
        return;
      }

      const ctx = canvas.getContext('2d');
      if (!ctx) {
        console.error('Failed to get 2D context for summaryChart');
        return;
      }

      if (this.chartInstance) {
        this.chartInstance.destroy();
        this.chartInstance = null;
      }

      console.log('Summary data:', JSON.stringify(this.summary, null, 2));

      if (
        this.summary &&
        Array.isArray(this.summary.labels) &&
        Array.isArray(this.summary.total_spots) &&
        Array.isArray(this.summary.occupied_spots) &&
        this.summary.labels.length > 0 &&
        this.summary.labels.length === this.summary.total_spots.length &&
        this.summary.labels.length === this.summary.occupied_spots.length
      ) {
        console.log('Rendering chart with data:', this.summary);
        canvas.style.display = 'block';
        message.style.display = 'none';

        try {
          this.chartInstance = new Chart(ctx, {
            type: 'bar',
            data: {
              labels: this.summary.labels,
              datasets: [
                {
                  label: 'Total Spots',
                  data: this.summary.total_spots,
                  backgroundColor: '#36A2EB',
                  borderColor: '#2b8ac6',
                  borderWidth: 1,
                },
                {
                  label: 'Occupied Spots',
                  data: this.summary.occupied_spots,
                  backgroundColor: '#FF6384',
                  borderColor: '#d94c6a',
                  borderWidth: 1,
                },
              ],
            },
            options: {
              responsive: true,
              maintainAspectRatio: true,
              aspectRatio: 2,
              scales: {
                y: {
                  beginAtZero: true,
                  title: { display: true, text: 'Number of Spots' },
                  ticks: { stepSize: 1 },
                },
                x: {
                  title: { display: true, text: 'Parking Lot' },
                },
              },
              plugins: {
                legend: { position: 'top' },
              },
            },
          });
          console.log('Chart instance created successfully');
        } catch (error) {
          console.error('Error creating chart:', error);
        }
      } else {
        console.warn('Invalid or empty summary data. Showing no-data message.');
        canvas.style.display = 'none';
        message.style.display = 'block';
      }
    }, 100),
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
      this.$router.push('/login');
    }
  }
};
</script>

<style scoped>
@import 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css';
.chart-container {
  position: relative;
  height: 300px;
  width: 100%;
}
#summaryChart {
  max-height: 300px;
  width: 100% !important;
}
</style>
```