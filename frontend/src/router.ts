import { createRouter, createWebHistory } from "vue-router";

import HomeView from "./views/HomeView.vue";

const APP_NAME = "Bifocal";

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/",
      name: "home",
      component: HomeView,
      meta: { title: "分析记录" },
    },
    {
      path: "/sessions/:id",
      name: "session",
      component: () => import("./views/SessionView.vue"),
      props: true,
      meta: { title: "分析流程" },
    },
    {
      path: "/sessions/:id/report",
      name: "report",
      component: () => import("./views/ReportView.vue"),
      props: true,
      meta: { title: "分析报告" },
    },
    {
      path: "/sessions/:id/final",
      name: "final",
      component: () => import("./views/FinalView.vue"),
      props: true,
      meta: { title: "终稿" },
    },
    {
      path: "/sessions/:id/interview",
      name: "interview",
      component: () => import("./views/InterviewView.vue"),
      props: true,
      meta: { title: "面试准备" },
    },
    {
      path: "/settings",
      name: "settings",
      component: () => import("./views/SettingsView.vue"),
      meta: { title: "模型设置" },
    },
  ],
  scrollBehavior(_to, _from, savedPosition) {
    return savedPosition ?? { top: 0 };
  },
});

router.afterEach((to) => {
  const title = typeof to.meta.title === "string" ? to.meta.title : "";
  document.title = title ? `${title} · ${APP_NAME}` : `${APP_NAME} · 双镜头简历优化`;
});
