import { createRouter, createWebHistory } from 'vue-router';
import Login from './components/Login.vue';
import Register from './components/Register.vue';
import AdminDashboard from './components/AdminDashboard.vue';
import UserDashboard from './components/UserDashboard.vue';
import PaymentPortal from './components/PaymentPortal.vue';

const routes = [
  { path: '/', redirect: '/login' },
  { path: '/login', component: Login },
  { path: '/register', component: Register },
  { 
    path: '/admin_dashboard', 
    component: AdminDashboard, 
    beforeEnter: (to, from, next) => {
      if (localStorage.getItem('role') === 'admin') next();
      else next('/login');
    }
  },
  { 
    path: '/user_dashboard', 
    component: UserDashboard, 
    beforeEnter: (to, from, next) => {
      if (localStorage.getItem('role') === 'user') next();
      else next('/login');
    }
  },
  { 
    path: '/payment/:reservationId', 
    component: PaymentPortal, 
    beforeEnter: (to, from, next) => {
      if (localStorage.getItem('role') === 'user') next();
      else next('/login');
    }
  }
];

const router = createRouter({
  history: createWebHistory(),
  routes
});

export default router;