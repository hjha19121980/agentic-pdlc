import { ViewportScroller } from '@angular/common';
import { provideHttpClient } from '@angular/common/http';
import { ApplicationConfig, inject, provideAppInitializer, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideRouter, withInMemoryScrolling } from '@angular/router';
import { routes } from './app.routes';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(routes, withInMemoryScrolling({ anchorScrolling: 'enabled', scrollPositionRestoration: 'enabled' })),
    provideHttpClient(),
    // Angular's anchor scrolling uses window.scrollTo (it ignores CSS scroll-margin), so leave room for the sticky header here.
    provideAppInitializer(() => inject(ViewportScroller).setOffset(() => [0, window.innerWidth <= 900 ? 84 : 92])),
  ],
};
