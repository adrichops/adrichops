"""Private collection shell; account details only come from the signed-in API."""
from html import escape
from datetime import date

def page(b):
 fields=[]
 for key,label,kind,attrs in [
  ('name','Knife name','text','required maxlength="120" placeholder="e.g. Nakagawa Ginsan gyuto"'),
  ('year','Year of purchase','number',f'min="1800" max="{date.today().year}" step="1" placeholder="Unknown is fine"'),
  ('maker','Maker / brand','text','list="maker-names" maxlength="120"'),
  ('sharpener','Sharpener','text','list="maker-names" maxlength="120" placeholder="Leave blank if unknown"'),
  ('steel','Steel','text','maxlength="120" placeholder="e.g. Ginsan, Aogami #2, VG10"'),
  ('length','Blade length (mm)','number','min="1" max="1000" step="0.1"'),
  ('height','Blade height at heel (mm)','number','min="1" max="300" step="0.1"'),
  ('handle_type','Handle type','text','list="handle-types" maxlength="120" placeholder="e.g. Octagonal wa"'),
  ('handle_material','Handle material','text','maxlength="120" placeholder="e.g. Ho wood / buffalo horn"')]:
  fields.append(f'<label>{label}<input name="{key}" type="{kind}" {attrs}></label>')
 shape_options=''.join(f'<option>{escape(k["name"])}</option>' for k in b.shape_library.SHAPES)
 return b.head('My collection — Adrichops','Keep a record of your knives, their makers and measurements.','/collection/')+b.header('My collection')+f'''<main id="main-content" class="page collection-page">
 <header class="library-heading"><div><p class="catalogue-label">Your knife notebook</p><h1>My collection</h1></div><p>The knives you own, and the details worth keeping.</p></header>
 <noscript><p>JavaScript is needed to sign in and save your collection.</p></noscript>
 <p data-collection-status role="status">Loading your collection…</p>
 <section data-account-gate hidden class="account-gate"><div class="eu-episode-card collection-welcome"><h2 class="eva-panel-title">YOUR KNIFE RECORD <span lang="ja">// 包丁の記録</span></h2><p>Keep the maker, steel and measurements together. Your collection follows your account across devices. Keep it private or choose to share it.</p><p>No email address is needed. Keep your username and recovery code somewhere safe: the code is how you reset a forgotten password.</p></div>
 <form data-account-form class="collection-form eu-episode-card"><h2 class="eva-panel-title">YOUR ACCOUNT <span lang="ja">// アカウント</span></h2><div class="account-tabs" role="group" aria-label="Account action"><button class="eu-btn" type="button" data-account-mode="login" aria-pressed="true">Sign in</button><button class="eu-btn" type="button" data-account-mode="signup" aria-pressed="false">Create account</button><button class="eu-btn" type="button" data-account-mode="recover" aria-pressed="false">Recover account</button></div>
 <label>Username<input name="username" required pattern="[a-zA-Z0-9_]{{3,30}}" minlength="3" maxlength="30" autocomplete="username" autocapitalize="none" spellcheck="false"><small>3–30 letters, numbers or underscores.</small></label>
 <label data-recovery-field hidden>Recovery code<input name="recovery" autocomplete="off" maxlength="64" spellcheck="false" autocapitalize="none" disabled></label>
 <label><span data-password-label>Password</span><input name="password" type="password" required minlength="12" maxlength="128" autocomplete="current-password"><small>At least 12 characters.</small></label>
 <button class="eu-btn button primary" data-account-submit>Sign in</button><p data-account-error role="alert"></p></form></section>
 <section data-recovery-notice hidden class="recovery-notice" aria-labelledby="recovery-title"><h2 id="recovery-title" class="eva-panel-title">SAVE YOUR RECOVERY CODE <span lang="ja">// 復旧コード</span></h2><p>This is shown once. Keep it with your username in a password manager or another safe place. A new code replaces the previous one.</p><code data-recovery-code></code><button class="eu-btn button" type="button" data-recovery-saved>I have saved the code</button></section>
 <section data-collection-workspace hidden><p data-public-notice hidden></p>
 <div class="collection-toolbar" data-owner-controls><p>Signed in as <strong data-username></strong> · <span data-knife-count></span></p><div><button class="eu-btn button primary" type="button" data-add-knife>Add a knife</button><button class="eu-btn button" type="button" data-export-collection>Export</button><button class="eu-btn button" type="button" data-signout>Sign out</button></div></div>
 <form data-visibility-form class="collection-visibility eu-episode-card"><h2 class="eva-panel-title">SHARING <span lang="ja">// 公開設定</span></h2><label>Collection visibility<select name="visibility"><option value="private">Private — only me</option><option value="public">Public — anyone with the link</option></select></label><p>Public shares all the knife details below and your username. Your password and recovery code stay private.</p><button class="eu-btn button" type="submit">Save visibility</button><p data-share-link hidden></p><p data-visibility-status role="status"></p></form>
 <h2 class="eva-panel-title">COLLECTION <span lang="ja">// コレクション</span></h2><div class="collection-summary" data-collection-summary></div>
 <label class="collection-search"><span data-collection-search-label>Find in your collection</span><input type="search" data-collection-search placeholder="Name, maker or steel"></label>
 <div data-collection-grid class="collection-grid"></div>
 <details class="collection-settings"><summary>ACCOUNT SETTINGS <span lang="ja">// アカウント設定</span></summary><p>Deleting your account permanently removes your collection. Export it first if you want to keep a copy.</p><form data-delete-account><label>Confirm your password<input type="password" name="password" required maxlength="128" autocomplete="current-password"></label><label><input type="checkbox" required> I want to permanently delete my account and knives.</label><button class="eu-btn button" type="submit">Delete my account</button><p role="alert" data-delete-error></p></form></details>
 </section>
 <dialog data-knife-dialog aria-labelledby="knife-form-title"><form data-knife-form class="collection-form"><div class="collection-dialog-head"><h2 id="knife-form-title" class="eva-panel-title">Add a knife <span lang="ja">// 包丁を登録</span></h2><button type="button" class="icon-button" data-close-knife aria-label="Close knife form">×</button></div><p>Only the name is required. Leave anything you don’t know blank.</p><div class="collection-fields">{''.join(fields)}<label>Knife shape<select name="shape"><option value="">Unknown / other</option>{shape_options}</select></label><label>Bevel<select name="bevel"><option value="">Unknown</option><option>Single</option><option>Double</option></select></label></div>
 <fieldset><legend>SPINE THICKNESS <span lang="ja">// 峰の厚さ</span> (mm)</legend><p>Measure on the spine at each point. Tip means 10 mm behind the very end.</p><div class="taper-fields"><label>At the heel<input type="number" name="taper_heel" min="0.1" max="30" step="0.01"></label><label>Halfway along<input type="number" name="taper_mid" min="0.1" max="30" step="0.01"></label><label>10 mm behind tip<input type="number" name="taper_tip" min="0.1" max="30" step="0.01"></label></div></fieldset><p data-knife-error role="alert"></p><button type="submit" class="eu-btn button primary">Save knife</button><button type="button" class="eu-btn button" data-cancel-knife>Cancel</button></form></dialog>
 <dialog data-remove-dialog aria-labelledby="remove-title"><h2 id="remove-title" class="eva-panel-title">Remove this knife? <span lang="ja">// 登録の削除</span></h2><p data-remove-name></p><p>This removes the record from your collection.</p><button type="button" class="eu-btn button" data-confirm-remove>Remove knife</button><button type="button" class="eu-btn button" data-cancel-remove>Keep it</button><p data-remove-error role="alert"></p></dialog>
 <datalist id="maker-names"></datalist><datalist id="handle-types"><option value="Octagonal wa"><option value="D-shaped wa"><option value="Oval wa"><option value="Western / yo"><option value="Integral"></datalist>
 </main><link rel="stylesheet" href="{b.asset_url('assets/css/collection.css')}"><script src="{b.asset_url('assets/js/collection.js')}" defer></script>'''+b.footer()
