import { Component } from 'react';

export default class ErrorBoundary extends Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (this.state.failed) {
      return <main className="main-content">
        <h1>Unable to display this page</h1>
        <button className="button primary" onClick={() => window.location.reload()}>Reload the app</button>
      </main>;
    }
    return this.props.children;
  }
}
