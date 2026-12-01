import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import OverviewPanel from "./OverviewPanel.jsx";

const application = {
  id: 1,
  institution: {
    name: "Sample Institute", institution_type: "government", state: "Karnataka", city: "Bengaluru",
    has_existing_aicte_approval: true, in_special_region: false, exclusively_for_women: true, exclusively_for_pwbd: false,
  },
  proposed_course: "Computer Science", course_level: "undergraduate", category: "new_course",
  programme_group: "engineering_and_technology", proposed_intake: 60, handbook_source_id: null,
};

const render = (app) => renderToString(<OverviewPanel application={app} checklist={null} onNavigate={() => {}} />);

describe("OverviewPanel", () => {
  it("shows the programme group by its readable name", () => {
    const html = render(application);
    expect(html).toContain("Programme group");
    expect(html).toContain("Engineering and Technology");
  });

  it("explains an application made before the programme group existed", () => {
    const html = render({ ...application, programme_group: null });
    expect(html).toContain("Not set (application made before this question existed)");
  });

  it("lists the special characteristics that were ticked", () => {
    const html = render(application);
    expect(html).toContain("Set up exclusively for women");
  });
});