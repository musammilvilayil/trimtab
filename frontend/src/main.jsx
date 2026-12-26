import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router";

import Layout, { TableLayout } from "./components/Layout.jsx";
import AccountPage from "./pages/AccountPage.jsx";
import CutPage from "./pages/CutPage.jsx";
import HomePage from "./pages/HomePage.jsx";
import NotFoundPage from "./pages/NotFoundPage.jsx";
import PeoplePage from "./pages/PeoplePage.jsx";
import PredictPage from "./pages/PredictPage.jsx";
import SetupPage from "./pages/SetupPage.jsx";
import "./styles/font.css";
import "./styles/base.css";
import "./styles/app.css";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<HomePage />} />
          <Route path="tables/:id" element={<TableLayout />}>
            <Route index element={<SetupPage />} />
            <Route path="cut" element={<CutPage />} />
            <Route path="predictions" element={<PredictPage />} />
          </Route>
          <Route path="people" element={<PeoplePage />} />
          <Route path="account" element={<AccountPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </StrictMode>,
);
