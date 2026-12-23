import { Navigate, Route, Routes } from "react-router-dom";
import { AnalysisPage } from "../features/analysis/AnalysisPage";
import { SuggestionsPage } from "../features/analysis/SuggestionsPage";
import { AssistantPage } from "../features/assistant/AssistantPage";
import { LoginPage } from "../features/auth/LoginPage";
import { ProfilePage } from "../features/auth/ProfilePage";
import { RegisterPage } from "../features/auth/RegisterPage";
import { CareerDetailsPage } from "../features/careers/CareerDetailsPage";
import { CareersPage } from "../features/careers/CareersPage";
import { DashboardPage } from "../features/dashboard/DashboardPage";
import { LandingPage } from "../features/landing/LandingPage";
import { LearningPlansPage } from "../features/learning-plans/LearningPlansPage";
import { ResumesPage } from "../features/resumes/ResumesPage";
import { SkillGapsPage } from "../features/skill-gaps/SkillGapsPage";
import { ProtectedRoute } from "../shared/components/ProtectedRoute";
import { AppShell } from "./layout/AppShell";

export function AppRouter() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/resumes" element={<ResumesPage />} />
          <Route path="/analysis" element={<AnalysisPage />} />
          <Route path="/suggestions" element={<SuggestionsPage />} />
          <Route path="/careers" element={<CareersPage />} />
          <Route path="/careers/:roleId" element={<CareerDetailsPage />} />
          <Route path="/skill-gaps" element={<SkillGapsPage />} />
          <Route path="/learning-plans" element={<LearningPlansPage />} />
          <Route path="/assistant" element={<AssistantPage />} />
          <Route path="/profile" element={<ProfilePage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
