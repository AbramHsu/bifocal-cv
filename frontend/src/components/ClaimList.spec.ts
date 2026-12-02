import { mount } from "@vue/test-utils";
import { expect, it } from "vitest";

import ClaimList from "./ClaimList.vue";

it("groups unsupported claims and shows the gate", () => {
  const wrapper = mount(ClaimList, { props: { claims: [
    { claim: "QPS 提升 300%", section: "experience", status: "unsupported", evidence: "", note: "" },
  ] } });
  expect(wrapper.text()).toContain("无依据");
  expect(wrapper.text()).toContain("QPS 提升 300%");
});
