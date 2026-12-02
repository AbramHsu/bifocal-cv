import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import StepNav from "./StepNav.vue";

describe("StepNav", () => {
  it("marks the current step from status", () => {
    const wrapper = mount(StepNav, { props: { status: "jd_ready" } });
    expect(wrapper.find('[data-step="jd"]').classes()).toContain("active");
  });

  it("renders all eight steps", () => {
    const wrapper = mount(StepNav, { props: { status: "created" } });
    expect(wrapper.findAll("[data-step]")).toHaveLength(8);
  });
});
