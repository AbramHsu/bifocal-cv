import { mount } from "@vue/test-utils";
import { expect, it } from "vitest";

import ScoreCard from "./ScoreCard.vue";

it("shows both the score and the verdict", () => {
  const wrapper = mount(ScoreCard, { props: { title: "过筛概率", tone: "screen", lens: { score: 72, verdict: "medium", subscores: [] } } });
  expect(wrapper.text()).toContain("72");
  expect(wrapper.text()).toContain("中等");
});
