import { Link } from '@tanstack/react-router'

export default function NotFoundPage() {
  return <main className="full-screen"><div className="panel panel-padding">
    <h1>Page not found</h1><Link className="button primary" to="/">Back to overview</Link>
  </div></main>
}
