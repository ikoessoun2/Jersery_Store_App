import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, listPage } from '@/api/api'
import { Alert, Empty, Loading, Modal, PageControls } from '@/components/Workspace'

type Photo = { id: number; image: string; alt_text: string; is_primary: boolean }
const path = '/api/product-images/'

/** Manage a named product gallery without exposing API identifiers to the operator. */
export default function ProductPhotos({ product, close }: {
  product: { id: number; name?: string }; close: () => void
}) {
  const [page, setPage] = useState(1)
  const [remove, setRemove] = useState<number | null>(null)
  const [notice, setNotice] = useState('')
  const client = useQueryClient()
  const key = ['product-photos', product.id]
  const photos = useQuery({
    queryKey: [...key, page],
    queryFn: () => listPage<Photo>(path, page, '', 20, { product: String(product.id) }),
  })
  const change = useMutation({
    mutationFn: async (action: { kind: 'upload'; data: FormData } | { kind: 'primary' | 'delete'; id: number }) => {
      if (action.kind === 'upload') return api(path, { method: 'POST', body: action.data })
      return api(`${path}${action.id}/`, action.kind === 'delete'
        ? { method: 'DELETE' }
        : { method: 'PATCH', body: { is_primary: true } })
    },
    onSuccess: (_, action) => {
      setRemove(null)
      if (action.kind === 'delete') setPage(1)
      setNotice({ upload: 'Photo uploaded.', primary: 'Main photo updated.', delete: 'Photo removed.' }[action.kind])
      void client.invalidateQueries({ queryKey: key })
      void client.invalidateQueries({ queryKey: ['directory', '/api/products/'] })
    },
  })

  function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setNotice('')
    const form = event.currentTarget
    const data = new FormData(form)
    data.set('product', String(product.id))
    data.set('is_primary', String(data.has('is_primary')))
    change.mutate({ kind: 'upload', data }, {
      onSuccess: () => form.reset(),
    })
  }

  return <Modal title={`Photos for ${product.name ?? 'product'}`}
    description="Choose a main photo to show first on the storefront." close={close}>
    <div className="dialog-body communication-form">
      {change.error && <Alert error={change.error} />}
      {notice && <p className="alert success" role="status">{notice}</p>}
      {photos.isPending && <Loading />}
      {photos.error && <Alert error={photos.error} />}
      {photos.data?.count === 0 && <Empty title="No photos yet" />}
      <ul className="product-photo-grid">
        {photos.data?.results.map((photo) => <li key={photo.id}>
          <img src={photo.image} alt={photo.alt_text} loading="lazy" />
          {photo.is_primary ? <strong>Main photo</strong>
            : <button type="button" className="button secondary compact" disabled={change.isPending}
              onClick={() => change.mutate({ kind: 'primary', id: photo.id })}>Make main</button>}
          {remove === photo.id ? <>
            <button type="button" className="button destructive compact" disabled={change.isPending}
              onClick={() => change.mutate({ kind: 'delete', id: photo.id })}>Confirm removal</button>
            <button type="button" className="button quiet compact" onClick={() => setRemove(null)}>Keep photo</button>
          </> : <button type="button" className="button quiet compact" onClick={() => setRemove(photo.id)}>Remove</button>}
        </li>)}
      </ul>
      {photos.data && photos.data.count > 20 && <PageControls data={photos.data} page={page} setPage={setPage} />}
      <form className="communication-form" onSubmit={upload}>
        <label className="form-field">Image file<input name="image" type="file"
          required accept="image/jpeg,image/png,image/webp" /></label>
        <label className="form-field">Image description<input name="alt_text" maxLength={255}
          placeholder="For example, navy training jersey from the front" /></label>
        <label><input name="is_primary" type="checkbox" /> Use as the main photo</label>
        <button type="submit" className="button primary" disabled={change.isPending}>Upload photo</button>
      </form>
    </div>
  </Modal>
}
