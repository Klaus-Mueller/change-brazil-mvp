import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { OverviewPage } from "./pages/OverviewPage";
import { SearchPage } from "./pages/SearchPage";
import { DeputyPage } from "./pages/DeputyPage";
import { SupplierPage } from "./pages/SupplierPage";
import { TypePage } from "./pages/TypePage";

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/buscar" element={<SearchPage />} />
        <Route path="/deputados/:id" element={<DeputyPage />} />
        <Route path="/fornecedores/:id" element={<SupplierPage />} />
        <Route path="/deputados/:deputyId/tipos/:tipo" element={<TypePage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}


