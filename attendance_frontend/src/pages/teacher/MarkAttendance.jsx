import { useEffect, useMemo, useState } from "react";
import { teacherApi } from "../../api/endpoints";
import { errorMessage } from "../../api/client";
import { ConfirmDialog, EmptyState, Spinner, StatusBadge, useToast } from "../../components/ui";
import { todayISO } from "../../utils/format";

export default function MarkAttendance() {
  const toast = useToast();
  const [classes, setClasses] = useState(null);
  const [classId, setClassId] = useState("");
  const [date, setDate] = useState(todayISO());
  const [students, setStudents] = useState(null);
  const [choices, setChoices] = useState({}); // studentId -> "PRESENT" | "ABSENT"
  const [confirming, setConfirming] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    teacherApi
      .classes()
      .then((rows) => {
        setClasses(rows);
        if (rows.length) setClassId(String(rows[0].id));
      })
      .catch((e) => setLoadError(errorMessage(e, "Could not load classes.")));
  }, []);

  // Load every student in the selected class for the chosen date (page_size max is 100).
  useEffect(() => {
    if (!classId) return;
    setStudents(null);
    setChoices({});
    setLoadError("");
    teacherApi
      .students({ class_id: classId, date, page_size: 100 })
      .then((res) => setStudents(res.results))
      .catch((e) => setLoadError(errorMessage(e, "Could not load students.")));
  }, [classId, date]);

  const pending = useMemo(() => {
    if (!students) return [];
    return students.filter((s) => s.attendance_status === "NOT_MARKED" && choices[s.id]);
  }, [students, choices]);

  const counts = useMemo(() => {
    const values = Object.values(choices);
    return {
      present: values.filter((v) => v === "PRESENT").length,
      absent: values.filter((v) => v === "ABSENT").length,
    };
  }, [choices]);

  const choose = (id, value) => setChoices((c) => ({ ...c, [id]: value }));

  const submit = async () => {
    setSubmitting(true);
    try {
      const res = await teacherApi.submitAttendance({
        school_class_id: Number(classId),
        attendance_date: date,
        records: pending.map((s) => ({ student_id: s.id, status: choices[s.id] })),
      });
      toast(`Attendance saved: ${res.present} present, ${res.absent} absent.`);
      setConfirming(false);
      setChoices({});
      const refreshed = await teacherApi.students({ class_id: classId, date, page_size: 100 });
      setStudents(refreshed.results);
    } catch (e) {
      toast(errorMessage(e, "Could not submit attendance."), "error");
    } finally {
      setSubmitting(false);
    }
  };

  if (classes && classes.length === 0) {
    return <EmptyState title="No classes assigned" hint="You need an assigned class before you can mark attendance." />;
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Mark attendance</h1>
          <p className="text-sm text-slate-500">Choose Present or Absent for each student, review, then submit.</p>
        </div>
        <div className="flex flex-wrap gap-3">
          <select className="input w-44" value={classId} onChange={(e) => setClassId(e.target.value)} disabled={!classes}>
            {(classes || []).map((c) => (
              <option key={c.id} value={c.id}>
                {c.class_name}-{c.section}
              </option>
            ))}
          </select>
          <input type="date" className="input w-44" max={todayISO()} value={date} onChange={(e) => setDate(e.target.value)} />
        </div>
      </div>

      {loadError && <p className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{loadError}</p>}
      {!students && !loadError && <Spinner />}

      {students && (
        <>
          <div className="card flex flex-wrap items-center justify-between gap-4">
            <p className="text-sm text-slate-600">
              Selected: <b className="text-emerald-700">{counts.present} present</b> ·{" "}
              <b className="text-rose-700">{counts.absent} absent</b> · {students.length - Object.keys(choices).length} not chosen
            </p>
            <div className="flex gap-2">
              <button
                className="btn-ghost"
                onClick={() => setChoices(Object.fromEntries(students.filter((s) => s.attendance_status === "NOT_MARKED").map((s) => [s.id, "PRESENT"])))}
              >
                Mark all present
              </button>
              <button className="btn-primary" disabled={pending.length === 0} onClick={() => setConfirming(true)}>
                Review & submit ({pending.length})
              </button>
            </div>
          </div>

          <div className="card overflow-hidden p-0">
            <table className="min-w-full divide-y divide-slate-200">
              <thead className="bg-slate-50">
                <tr>
                  <th className="th">Student ID</th>
                  <th className="th">Name</th>
                  <th className="th">Already recorded</th>
                  <th className="th">Mark</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {students.map((s) => {
                  const locked = s.attendance_status !== "NOT_MARKED";
                  const choice = choices[s.id];
                  return (
                    <tr key={s.id}>
                      <td className="td font-mono">{s.student_id}</td>
                      <td className="td">{s.full_name}</td>
                      <td className="td"><StatusBadge status={s.attendance_status} /></td>
                      <td className="td">
                        <div className="flex gap-2">
                          <button
                            disabled={locked}
                            aria-pressed={choice === "PRESENT"}
                            onClick={() => choose(s.id, "PRESENT")}
                            className={`rounded-lg border px-3 py-1 text-sm ${choice === "PRESENT" ? "border-emerald-600 bg-emerald-600 text-white" : "border-slate-300"} disabled:opacity-40`}
                          >
                            Present
                          </button>
                          <button
                            disabled={locked}
                            aria-pressed={choice === "ABSENT"}
                            onClick={() => choose(s.id, "ABSENT")}
                            className={`rounded-lg border px-3 py-1 text-sm ${choice === "ABSENT" ? "border-rose-600 bg-rose-600 text-white" : "border-slate-300"} disabled:opacity-40`}
                          >
                            Absent
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {students.length === 0 && <EmptyState title="No students in this class" />}
          </div>
        </>
      )}

      <ConfirmDialog
        open={confirming}
        title="Submit attendance?"
        message={`Save ${pending.length} new record(s) for ${date}: ${pending.filter((s) => choices[s.id] === "PRESENT").length} present, ${pending.filter((s) => choices[s.id] === "ABSENT").length} absent. Absent students will be notified. Records already saved are not overwritten.`}
        confirmLabel={submitting ? "Saving..." : "Submit"}
        onConfirm={submit}
        onCancel={() => setConfirming(false)}
      />
    </div>
  );
}
