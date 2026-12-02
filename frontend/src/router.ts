import { createRouter, createWebHistory } from "vue-router";

import HomeView from "./views/HomeView.vue";
import SessionView from "./views/SessionView.vue";
import SettingsView from "./views/SettingsView.vue";
import ReportView from "./views/ReportView.vue";
import FinalView from "./views/FinalView.vue";
import InterviewView from "./views/InterviewView.vue";

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "home", component: HomeView },
    { path: "/sessions/:id", name: "session", component: SessionView, props: true },
    { path: "/sessions/:id/report", name: "report", component: ReportView, props: true },
    { path: "/sessions/:id/final", name: "final", component: FinalView, props: true },
    { path: "/sessions/:id/interview", name: "interview", component: InterviewView, props: true },
    { path: "/settings", name: "settings", component: SettingsView },
  ],
});
