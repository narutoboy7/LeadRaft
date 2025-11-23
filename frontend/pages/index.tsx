import { useState, useEffect, useRef } from "react";
import { useAuth } from "@clerk/nextjs";
import { motion, AnimatePresence } from "framer-motion";
import { Search, Save, Download, ChevronLeft, ChevronRight, Loader2 } from "lucide-react";

import FiltersPanel from "../components/filters/FiltersPanel";
import SaveSearchModal from "../components/SaveSearchModal";
import ExportModal from "../components/ExportModal";
import BulkActionsBar from "../components/BulkActionsBar";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";

interface SearchResult {
  id: number;
  full_name: string;
  company_name: string;
  title: string;
  email: string;
  country: string;
  industry: string;
}

interface Pagination {
  page: number;
  page_size: number;
  total_count: number;
  total_pages: number;
}

export default function Home() {
  const { getToken, isSignedIn } = useAuth();
  const [filters, setFilters] = useState<any>({ page: 1, page_size: 50 });
  const [results, setResults] = useState<SearchResult[]>([]);
  const [pagination, setPagination] = useState<Pagination | null>(null);
  const [loading, setLoading] = useState(false);
  const [showSaveModal, setShowSaveModal] = useState(false);
  const [showExportModal, setShowExportModal] = useState(false);
  const [estimatedCount, setEstimatedCount] = useState(0);
  
  // Bulk selection state
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  
  // Real-time count state
  const [liveCount, setLiveCount] = useState<number | null>(null);
  const [countLoading, setCountLoading] = useState(false);
  const countDebounceTimer = useRef<NodeJS.Timeout>();

  // Check for loaded search filters in URL
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const filtersParam = params.get('filters');
    if (filtersParam) {
      try {
        const loadedFilters = JSON.parse(decodeURIComponent(filtersParam));
        setFilters({ ...loadedFilters, page: 1, page_size: 50 });
      } catch (error) {
        console.error('Failed to parse filters from URL:', error);
      }
    }
  }, []);

  async function runSearch() {
    setLoading(true);
    try {
      const res = await fetch("http://localhost:8000/api/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(filters),
      });
      const data = await res.json();
      setResults(data.results || []);
      setPagination(data.pagination);
    } catch (error) {
      console.error("Search failed:", error);
    } finally {
      setLoading(false);
    }
  }

  const handleFilterChange = (newFilters: any) => {
    setFilters({ ...newFilters, page: 1, page_size: 50 });
  };

  const handlePageChange = (newPage: number) => {
    const updatedFilters = { ...filters, page: newPage };
    setFilters(updatedFilters);
    // Auto-run search when page changes
    setTimeout(() => runSearch(), 100);
  };

  const fetchEstimatedCount = async () => {
    try {
      const res = await fetch("http://localhost:8000/api/search/count", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(filters),
      });
      const data = await res.json();
      setEstimatedCount(data.count || 0);
      setShowExportModal(true);
    } catch (error) {
      console.error("Failed to get count:", error);
      alert("Failed to estimate export size");
    }
  };

  const handleSaveSearch = async (name: string, description: string) => {
    if (!isSignedIn) {
      alert('Please sign in to save searches');
      return;
    }

    try {
      const token = await getToken();
      const response = await fetch('http://localhost:8000/api/saved-searches', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          name,
          description,
          filters: filters,
        }),
      });

      if (response.ok) {
        setShowSaveModal(false);
        alert('Search saved successfully!');
      } else {
        alert('Failed to save search');
      }
    } catch (error) {
      console.error('Failed to save search:', error);
      alert('Failed to save search');
    }
  };

  // Real-time count with debouncing
  useEffect(() => {
    if (countDebounceTimer.current) {
      clearTimeout(countDebounceTimer.current);
    }

    // Only fetch count if there are active filters
    const hasFilters = Object.keys(filters).some(
      key => key !== 'page' && key !== 'page_size' && filters[key]
    );

    if (!hasFilters) {
      setLiveCount(null);
      return;
    }

    countDebounceTimer.current = setTimeout(async () => {
      setCountLoading(true);
      try {
        const res = await fetch("http://localhost:8000/api/search/count", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(filters),
        });
        const data = await res.json();
        setLiveCount(data.count || 0);
      } catch (error) {
        console.error("Failed to get live count:", error);
      } finally {
        setCountLoading(false);
      }
    }, 500);

    return () => {
      if (countDebounceTimer.current) {
        clearTimeout(countDebounceTimer.current);
      }
    };
  }, [filters]);

  // Bulk selection handlers
  const toggleSelectAll = () => {
    if (selectedIds.length === results.length) {
      setSelectedIds([]);
    } else {
      setSelectedIds(results.map(r => r.id));
    }
  };

  const toggleSelectRow = (id: number) => {
    setSelectedIds(prev => 
      prev.includes(id) ? prev.filter(i => i !== id) : [...prev, id]
    );
  };

  const handleBulkExport = async () => {
    if (selectedIds.length === 0) return;

    try {
      const token = await getToken();
      const response = await fetch('http://localhost:8000/api/exports/bulk', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          lead_ids: selectedIds,
          format: 'csv'
        }),
      });

      if (response.ok) {
        alert(`Export started for ${selectedIds.length} leads!`);
        setSelectedIds([]);
      } else {
        alert('Failed to create export');
      }
    } catch (error) {
      console.error('Bulk export error:', error);
      alert('Failed to create export');
    }
  };

  return (
    <div className="min-h-screen bg-background font-sans">
      <div className="container mx-auto p-6 space-y-8">
        <div className="flex flex-col space-y-2">
          <h1 className="text-4xl font-bold tracking-tight">Lead Search</h1>
          <p className="text-muted-foreground">
            Find and connect with your ideal prospects using advanced filters.
          </p>
        </div>
        
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
          {/* Filters Sidebar */}
          <div className="lg:col-span-1">
            <FiltersPanel 
              onFilterChange={handleFilterChange}
              currentFilters={filters}
            />
          </div>

          {/* Results Area */}
          <div className="lg:col-span-3 space-y-6">
            <Card className="border-none shadow-md bg-card/50 backdrop-blur-sm">
              <CardHeader className="pb-4">
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle>Search Results</CardTitle>
                    <CardDescription>
                      {pagination ? `Showing ${results.length} of ${pagination.total_count} leads` : "Start searching to see results"}
                      {liveCount !== null && (
                        <span className="ml-2">
                          {countLoading ? (
                            <Loader2 className="inline h-3 w-3 animate-spin ml-1" />
                          ) : (
                            `• ~${liveCount.toLocaleString()} matches`
                          )}
                        </span>
                      )}
                    </CardDescription>
                  </div>
                  <div className="flex space-x-2">
                    <Button onClick={runSearch} disabled={loading}>
                      {loading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Search className="mr-2 h-4 w-4" />}
                      Search
                    </Button>
                    
                    {isSignedIn && results.length > 0 && (
                      <>
                        <Button variant="outline" onClick={() => setShowSaveModal(true)}>
                          <Save className="mr-2 h-4 w-4" />
                          Save
                        </Button>
                        
                        <Button variant="secondary" onClick={fetchEstimatedCount}>
                          <Download className="mr-2 h-4 w-4" />
                          Export
                        </Button>
                      </>
                    )}
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="rounded-md border bg-card">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead className="w-12">
                          {results.length > 0 && (
                            <input
                              type="checkbox"
                              checked={selectedIds.length === results.length && results.length > 0}
                              onChange={toggleSelectAll}
                              className="h-4 w-4 rounded border-gray-300"
                            />
                          )}
                        </TableHead>
                        <TableHead>Name</TableHead>
                        <TableHead>Company</TableHead>
                        <TableHead>Title</TableHead>
                        <TableHead>Email</TableHead>
                        <TableHead>Country</TableHead>
                        <TableHead>Industry</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {loading ? (
                        Array.from({ length: 5 }).map((_, i) => (
                          <TableRow key={i}>
                            <TableCell><Skeleton className="h-4 w-4" /></TableCell>
                            <TableCell><Skeleton className="h-4 w-[150px]" /></TableCell>
                            <TableCell><Skeleton className="h-4 w-[120px]" /></TableCell>
                            <TableCell><Skeleton className="h-4 w-[100px]" /></TableCell>
                            <TableCell><Skeleton className="h-4 w-[180px]" /></TableCell>
                            <TableCell><Skeleton className="h-4 w-[80px]" /></TableCell>
                            <TableCell><Skeleton className="h-4 w-[100px]" /></TableCell>
                          </TableRow>
                        ))
                      ) : results.length === 0 ? (
                        <TableRow>
                          <TableCell colSpan={7} className="h-24 text-center">
                            No results found. Try adjusting your filters.
                          </TableCell>
                        </TableRow>
                      ) : (
                        results.map((r) => (
                          <TableRow key={r.id} className="group">
                            <TableCell>
                              <input
                                type="checkbox"
                                checked={selectedIds.includes(r.id)}
                                onChange={() => toggleSelectRow(r.id)}
                                onClick={(e) => e.stopPropagation()}
                                className="h-4 w-4 rounded border-gray-300"
                              />
                            </TableCell>
                            <TableCell className="font-medium">{r.full_name || '-'}</TableCell>
                            <TableCell>{r.company_name || '-'}</TableCell>
                            <TableCell>{r.title || '-'}</TableCell>
                            <TableCell className="text-muted-foreground">{r.email || '-'}</TableCell>
                            <TableCell>{r.country || '-'}</TableCell>
                            <TableCell>
                              {r.industry ? (
                                <Badge variant="secondary" className="font-normal">
                                  {r.industry}
                                </Badge>
                              ) : '-'}
                            </TableCell>
                          </TableRow>
                        ))
                      )}
                    </TableBody>
                  </Table>
                </div>

                {/* Pagination Controls */}
                {pagination && pagination.total_pages > 1 && (
                  <div className="flex items-center justify-end space-x-2 py-4">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handlePageChange(pagination.page - 1)}
                      disabled={pagination.page === 1}
                    >
                      <ChevronLeft className="h-4 w-4" />
                      Previous
                    </Button>
                    <div className="text-sm text-muted-foreground">
                      Page {pagination.page} of {pagination.total_pages}
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handlePageChange(pagination.page + 1)}
                      disabled={pagination.page === pagination.total_pages}
                    >
                      Next
                      <ChevronRight className="h-4 w-4" />
                    </Button>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
      
      {/* Bulk Actions Bar */}
      <BulkActionsBar
        selectedCount={selectedIds.length}
        onClearSelection={() => setSelectedIds([])}
        onExport={handleBulkExport}
      />
      
      <AnimatePresence>
        {showSaveModal && (
          <SaveSearchModal
            filters={filters}
            onSave={handleSaveSearch}
            onClose={() => setShowSaveModal(false)}
          />
        )}
        
        {showExportModal && (
          <ExportModal
            filters={filters}
            estimatedCount={estimatedCount}
            onClose={() => setShowExportModal(false)}
          />
        )}
      </AnimatePresence>
    </div>
  );
}

