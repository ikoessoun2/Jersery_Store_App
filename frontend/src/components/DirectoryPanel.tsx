import type { ReactNode } from 'react'
import RelatedPicker from './RelatedPicker'
import { Alert, Empty, Loading, PageControls, SearchBar } from './Workspace'
import { useDirectory } from './useDirectory'

type Filter = { key: string; label: string } & (
  { options: [string, string][] } | { relation: string; placeholder: string }
)

/** Share server-driven search, named filters, and request states across operator tables. */
export default function DirectoryPanel<T>({
  path, title, searchLabel, headings, renderRow, rowKey, filters = [],
  emptyHint, emptyAction, initialSearch,
}: {
  path: string; title: string; searchLabel: string; headings: string[]
  renderRow: (row: T) => ReactNode; rowKey: (row: T) => string | number; filters?: Filter[]
  emptyHint?: string; emptyAction?: ReactNode; initialSearch?: string
}) {
  const directory = useDirectory<T>(path, initialSearch)
  const data = directory.query.data
  const filtered = Boolean(directory.search || Object.values(directory.filters).some(Boolean))

  return <section className="panel directory" aria-label={title}>
    <div className="directory-header">
      <SearchBar value={directory.input} onChange={directory.setInput}
        onSearch={directory.onSearch} placeholder={searchLabel} />
      {filters.map((filter) => 'options' in filter ? <select key={filter.key} aria-label={filter.label}
        value={directory.filters[filter.key] ?? ''} onChange={(event) => directory.onFilter(filter.key, event.target.value)}>
        <option value="">{filter.label}</option>
        {filter.options.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
      </select> : <RelatedPicker key={filter.key} path={filter.relation}
        label={filter.label} placeholder={filter.placeholder} value={directory.filters[filter.key] ?? ''}
        onChange={(value) => directory.onFilter(filter.key, value)} allowClear />)}
      {directory.query.isFetching && data && <span className="subtle" role="status">Updating…</span>}
    </div>
    {directory.query.isPending && <Loading />}
    {directory.query.isError && <div className="panel-padding">
      <Alert error={directory.query.error} />
      <button className="button secondary" type="button" onClick={() => {
        if (directory.page > 1) directory.setPage(1)
        else void directory.query.refetch()
      }}>{directory.page > 1 ? 'Return to first page' : 'Try again'}</button>
    </div>}
    {data && !directory.query.isError && <>
      {data.results.length ? <div className="table-scroll">
        <table>
          <thead><tr>{headings.map((heading) => <th key={heading} scope="col">{heading}</th>)}</tr></thead>
          <tbody>{data.results.map((row) => <tr key={rowKey(row)}>{renderRow(row)}</tr>)}</tbody>
        </table>
      </div> : <>
        <Empty title={filtered ? 'No matching records' : 'No records yet'}
          description={filtered ? 'Try a different search or change the filters.' : emptyHint} />
        {!filtered && emptyAction && <div className="directory-empty-action">{emptyAction}</div>}
      </>}
      <PageControls data={data} page={directory.page} setPage={directory.setPage} />
    </>}
  </section>
}
