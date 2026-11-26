import React, { createContext, useContext, useEffect, useState } from 'react';

const Navigation = createContext(null);
const legacyPaths = { start: '/', grafik: '/grafik', karnety: '/karnety', kluby: '/kluby', konto: '/konto' };

function currentPath() {
  return window.location.pathname.replace(/\/+$/, '') || '/';
}

export function NavigationProvider({ children }) {
  const [path, setPath] = useState(() => {
    // Preserve old bookmarks and Stripe return URLs containing section anchors.
    const legacy = legacyPaths[window.location.hash.slice(1)];
    if (legacy && window.location.pathname === '/') {
      window.history.replaceState(null, '', legacy + window.location.search);
    }
    return currentPath();
  });

  useEffect(() => {
    const onPopState = () => setPath(currentPath());
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  function navigate(href) {
    if (href === window.location.pathname + window.location.search) return;
    window.history.pushState(null, '', href);
    setPath(currentPath());
  }

  return <Navigation.Provider value={{ path, navigate }}>{children}</Navigation.Provider>;
}

export const useNavigation = () => useContext(Navigation);

export function Link({ href, onClick, children, ...props }) {
  const { path, navigate } = useNavigation();
  const active = href === '/' ? path === '/' : path === href || path.startsWith(href + '/');
  return <a {...props} href={href} aria-current={active ? 'page' : undefined} onClick={event => {
    onClick?.(event);
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || props.target || props.download !== undefined) return;
    event.preventDefault();
    navigate(href);
  }}>{children}</a>;
}

