import { useState } from "react";

export default function Home() {
  const [filters, setFilters] = useState({});
  const [preview, setPreview] = useState([]);

  async function runSearch() {
    const res = await fetch("http://localhost:8000/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(filters),
    });
    const data = await res.json();
    setPreview(data.preview);
  }

  return (
    <div className="container mx-auto p-8">
      <h1 className="text-2xl font-bold">LeadDB</h1>
      <div className="grid grid-cols-4 gap-4 mt-4">
        <div className="col-span-1">
          {/* filters: industry, country, title, seniority, technologies */}
          {/* render form inputs, update `filters` state */}
          <div className="flex flex-col gap-2">
            <label className="font-bold">Keywords</label>
            <input
              type="text"
              className="border p-2 rounded"
              placeholder="Search keywords..."
              onChange={(e) =>
                setFilters({ ...filters, keywords: e.target.value })
              }
            />
            <label className="font-bold">Industry</label>
            <input
              type="text"
              className="border p-2 rounded"
              placeholder="Industry..."
              onChange={(e) =>
                setFilters({
                  ...filters,
                  industry: e.target.value ? [e.target.value] : undefined,
                })
              }
            />
            <label className="font-bold">Country</label>
            <input
              type="text"
              className="border p-2 rounded"
              placeholder="Country..."
              onChange={(e) =>
                setFilters({
                  ...filters,
                  country: e.target.value ? [e.target.value] : undefined,
                })
              }
            />
          </div>
        </div>
        <div className="col-span-3">
          <button
            onClick={runSearch}
            className="bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600"
          >
            Apply
          </button>
          <table className="w-full mt-4 border-collapse border">
            <thead>
              <tr className="bg-gray-100">
                <th className="border p-2">Name</th>
                <th className="border p-2">Company</th>
                <th className="border p-2">Title</th>
                <th className="border p-2">Email</th>
              </tr>
            </thead>
            <tbody>
              {preview.map((r: any) => (
                <tr key={r.id} className="border-b">
                  <td className="border p-2">{r.full_name}</td>
                  <td className="border p-2">{r.company_name}</td>
                  <td className="border p-2">{r.title}</td>
                  <td className="border p-2">{r.email}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
