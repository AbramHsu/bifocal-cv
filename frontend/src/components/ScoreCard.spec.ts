import { mount } from "@vue/test-utils";
import { expect, it } from "vitest";

import ScoreCard from "./ScoreCard.vue";

it("shows both the score and the verdict", () => {
  const wrapper = mount(ScoreCard, { props: { title: "过筛概率", tone: "screen", lens: { score: 72, verdict: "medium", subscores: [] } } });
  expect(wrapper.text()).toContain("72");
  expect(wrapper.text()).toContain("中等");
});

it("renders screening blockers prominently", () => {
  const wrapper = mount(ScoreCard, {
    props: {
      title: "过筛概率",
      tone: "screen",
      lens: {
        score: 40,
        verdict: "low",
        subscores: [],
        blockers: [{ requirement_id: "r1", text: "缺少必备的 Python 经验" }],
      },
    },
  });
  expect(wrapper.text()).toContain("阻断项");
  expect(wrapper.text()).toContain("缺少必备的 Python 经验");
});
