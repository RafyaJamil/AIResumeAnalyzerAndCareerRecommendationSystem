import { Navigate, Route, Routes } from "react-router-dom";
import { AnalysisPage } from "../features/analysis/AnalysisPage";
import { AssistantPage } from "../features/assistant/AssistantPage";
import { LoginPage } from "../features/auth/LoginPage";
import { RegisterPage } from "../features/auth/RegisterPage";
import { CareersPage } from "../features/careers/CareersPage";
import { DashboardPage } from "../features/dashboard/DashboardPage";
import { LearningPlansPage } from "../features/learning-plans/LearningPlansPage";
import { ResumesPage } from "../features/resumes/ResumesPage";
import { SkillGapsPage } from "../features/skill-gaps/SkillGapsPage";
import { ProtectedRoute } from "../shared/components/ProtectedRoute";
import { AppShell } from "./layout/AppShell";

export function AppRouter() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route index element={<DashboardPage />} />
          <Route path="/resumes" element={<ResumesPage />} />
          <Route path="/analysis" element={<AnalysisPage />} />
          <Route path="/careers" element={<CareersPage />} />
          <Route path="/skill-gaps" element={<SkillGapsPage />} />
          <Route path="/learning-plans" element={<LearningPlansPage />} />
          <Route path="/assistant" element={<AssistantPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
