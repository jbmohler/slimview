# SlimView Implementation Plan

## Phase 1: Core Backend

### 1.1 DigiKam Database Reader (`app/digikam.py`) ✓
- [x] Create module with read-only SQLite connection helper
- [x] `get_albums()` - list all albums with photo counts, sorted by path
- [x] `get_album(album_id)` - single album with metadata
- [x] `get_photos(album_id)` - photos in album with dates and captions
- [x] `get_photo(photo_id)` - single photo with full path resolution
- [x] Handle missing/corrupt database gracefully
- [x] Write unit tests against dev database (15 tests)

### 1.2 Thumbnail Generator (`app/thumbnails.py`) ✓
- [x] `get_thumbnail_path(photo_id, album_id)` - returns cache path
- [x] `generate_thumbnail(source_path, dest_path)` - creates thumbnail
  - 300x300 max, maintain aspect ratio
  - EXIF orientation handling via `ImageOps.exif_transpose`
  - JPEG quality 80
  - Create parent directories as needed
- [x] Lazy generation: check cache first, generate on miss
- [x] Fallback to full-size if generation fails

### 1.3 Authentication (`app/auth.py`)
- [ ] Load tokens from JSON file at startup
- [ ] `validate_token(token)` - returns user info or None
- [ ] FastAPI dependency for protected routes
- [ ] Token from cookie (`slimview_token`) or query param (`?token=`)
- [ ] Login route sets secure cookie
- [ ] Logout route clears cookie

## Phase 2: Routes and Views

### 2.1 Route Structure (`app/main.py`) ✓
- [x] Setup Jinja2 templates with base_path context
- [x] `GET /` - redirect to /albums (auth check deferred to Phase 1.3)
- [ ] `GET /login` - login form (Phase 1.3)
- [ ] `POST /login` - validate token, set cookie, redirect (Phase 1.3)
- [ ] `POST /logout` - clear cookie, redirect to login (Phase 1.3)
- [x] `GET /albums` - album listing (protection deferred to Phase 1.3)
- [x] `GET /albums/{id}` - photo grid for album (protection deferred to Phase 1.3)
- [x] `GET /photo/{id}` - serve full-size photo (protection deferred to Phase 1.3)
- [x] `GET /thumb/{id}` - serve thumbnail (actual generation in Phase 1.2)
- [x] Keep `/health` unprotected for monitoring

### 2.2 Error Handling
- [ ] Custom 404 page
- [ ] Custom error page for DB/IO errors
- [ ] Graceful handling of missing photos (placeholder or skip)

## Phase 3: Templates

### 3.1 Base Template (`app/templates/base.html`) ✓
- [x] HTML5 doctype, charset, viewport
- [x] Include reset.css and main.css
- [x] Include Alpine.js from CDN
- [x] Block for title, content
- [x] Base path variable for all URLs
- [x] Simple header with app name and nav slot

### 3.2 Login Page (`app/templates/login.html`)
- [ ] Simple form: token input + submit (Phase 1.3)
- [ ] Error message display
- [ ] Minimal styling

### 3.3 Albums Page (`app/templates/albums.html`) ✓
- [x] Grid/list of albums
- [x] Show: album name, photo count, date
- [ ] Thumbnail preview (first photo or folder icon) - enhancement
- [x] Link to album detail

### 3.4 Album Detail Page (`app/templates/album.html`) ✓
- [x] Album title and metadata
- [x] Photo grid with thumbnails
- [x] Photo caption below thumbnail
- [x] Lightbox for full-size viewing (Alpine.js)
  - [x] Click thumbnail to open
  - [x] Keyboard nav (left/right arrows, escape to close)
  - [x] Show caption and date in lightbox
- [x] Back link to albums list

## Phase 4: Styling ✓

### 4.1 CSS Variables (`static/css/main.css`) ✓
- [x] Color scheme (dark theme for photo viewing)
- [x] Spacing scale (xs through xl)
- [x] Typography (system fonts)
- [x] Responsive breakpoints (640px, 1024px)

### 4.2 Component Styles ✓
- [x] `.page-header` - app header
- [x] `.album-list` - albums page grid
- [x] `.album-card` - individual album preview
- [x] `.photo-grid` - photo thumbnails grid
- [x] `.photo-card` - individual thumbnail with caption
- [x] `.lightbox` - fullscreen overlay
- [x] `.lightbox-image` - centered photo
- [x] `.lightbox-caption` - photo info display
- [x] `.login-form` - centered login box (ready for auth)
- [ ] `.error-page` - error display (deferred)

### 4.3 Responsive Design ✓
- [x] Mobile: 2 columns for photos
- [x] Desktop: auto-fill grid columns
- [x] Lightbox navigation sized for touch

## Phase 5: Integration and Polish

### 5.1 Docker Dev Workflow
- [ ] Update Dockerfile if needed
- [ ] Create `docker-compose.yml` for dev with mounted volumes:
  - `./dev/photos:/photos:ro`
  - `./dev/digikam4.db:/data/digikam4.db:ro`
  - `./dev/cache:/cache`
  - `./dev/tokens.json:/config/tokens.json:ro`
- [ ] Create sample `dev/tokens.json`
- [ ] Document dev workflow in README

### 5.2 Testing
- [ ] Unit tests for digikam.py queries
- [ ] Unit tests for auth token validation
- [ ] Update test_server.py for new routes
- [ ] Manual test of full flow: login -> browse -> lightbox

### 5.3 Documentation
- [ ] Update README with final usage instructions
- [ ] Document token generation/management
- [ ] Production deployment notes (reverse proxy, HTTPS)

## Phase 6: Future Enhancements (Not MVP)

These are out of scope for initial implementation but noted for later:

- [ ] Album cover image selection
- [ ] Date range display on albums
- [ ] Sorting options (date, name)
- [ ] Search/filter within album
- [ ] Slideshow mode
- [ ] Download original button
- [ ] Admin UI for token management
- [ ] Token expiry
- [ ] Per-album permissions

---

## Bugs/Tweaks

- [ ] **Date format**: Album and photo dates currently display in ISO format; should be "mmm. dd yyyy" (e.g., "Jan. 15 2024")
- [ ] **Lightbox arrows**: Left/right navigation arrows are slightly below vertical center; should be centered
- [ ] **Repository title**: Add JSON config option for a custom gallery title displayed in the upper right header
- [ ] **Branding placement**: Move "SlimView" branding from header to a small fixed footer
- [ ] **Nested albums**: DigiKam supports hierarchical albums; add support for browsing nested album structure and update dev data to include nested album examples

---

## Implementation Order

Recommended sequence:
1. **1.1** DigiKam reader - foundation for everything
2. **2.1** Basic routes (albums list, album detail) with dummy templates
3. **3.1-3.4** Templates - get pages rendering
4. **1.2** Thumbnails - make photo grid work
5. **4.1-4.3** Styling - make it look decent
6. **1.3 + 2.1** Auth - lock it down
7. **5.1-5.3** Integration and docs

This order allows testing each layer before adding the next.
