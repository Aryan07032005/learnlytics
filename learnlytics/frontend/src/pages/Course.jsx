// One course: tabs for materials, assessments, question bank and students.
import { useState } from "react";
import { Loaded, useData } from "../ui";
import Materials from "./Materials";
import Questions from "./Questions";
import Assessments from "./Assessments";
import Students from "./Students";

export default function Course({ id, user, topicId, materialId }) {
  const state = useData(`/courses/${id}`);
  const [tab, setTab] = useState("Materials");
  const staff = user.role !== "student";
  const tabs = ["Materials", "Assessments", ...(staff ? ["Question bank", "Students"] : [])];
  return (
    <Loaded state={state}>{(course) => {
      const props = { course, user, staff, reloadCourse: state.reload };
      return (
        <>
          <h2>{course.code} · {course.title}</h2>
          <p className="muted">{course.description}</p>
          <div className="tabs">{tabs.map((t) =>
            <button key={t} className={t === tab ? "active" : ""} onClick={() => setTab(t)}>{t}</button>)}</div>
          {tab === "Materials" && <Materials {...props} topicId={topicId} materialId={materialId} />}
          {tab === "Assessments" && <Assessments {...props} />}
          {tab === "Question bank" && <Questions {...props} />}
          {tab === "Students" && <Students {...props} />}
        </>
      );
    }}</Loaded>
  );
}
