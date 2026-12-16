"""Local manuscript picker and standalone HTML packager. No web server or hosted upload."""
import argparse
import base64
import json
import os
from pathlib import Path
import tempfile
import threading
import webbrowser
from queue import Empty, Queue

from cutline import ROOT, manuscript, run
from review import analyze, publish


def standalone(folder):
    def inline(name, mime):
        return 'data:'+mime+';base64,'+base64.b64encode((folder/name).read_bytes()).decode()
    def read(name):
        return (folder/name).read_text(encoding='utf8')

    html = read('index.html').replace('href="mark.svg"', 'href="'+inline('mark.svg','image/svg+xml')+'"')
    css = read('cutline.css').replace('url(harbour.webp)','var(--illustration)')
    css = ':root{--illustration:url('+inline('harbour.webp','image/webp')+')}\n'+css
    html = html.replace('<link rel="stylesheet" href="cutline.css">', '<style>'+css+'</style>')
    scripts = []
    for name in ('edition.js','app.js'):
        html = html.replace(f'<script defer src="{name}"></script>', '')
        scripts.append('<script>'+read(name)+'</script>')
    return html.replace('</body>', '\n'.join(scripts)+'\n</body>')


def build_desk(text, receipt, title, author):
    with tempfile.TemporaryDirectory() as folder:
        report = analyze(text,receipt)
        publish(report,Path(folder),title,author)
        return standalone(Path(folder))


def picker():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    root = tk.Tk()
    root.title('Cutline  /  New manuscript')
    root.geometry('650x680')
    root.minsize(530,580)
    panel = ttk.Frame(root,padding=24)
    panel.pack(expand=True,fill='both')
    panel.columnconfigure(0,weight=1)
    panel.rowconfigure(5,weight=1)
    status = tk.StringVar(value='Choose a UTF-8 file. Start each chapter with ## and its title.')
    title, author = tk.StringVar(), tk.StringVar()
    provider = tk.StringVar(value='opencode')
    events = Queue()
    source = ''
    busy = False

    def choose():
        nonlocal source
        path = filedialog.askopenfilename(filetypes=[('Manuscript','*.md *.txt'),('All files','*')])
        if not path:
            return
        try:
            text = Path(path).read_text(encoding='utf-8-sig')
            book = manuscript(text)
        except (OSError, ValueError) as exc:
            messagebox.showerror('Cannot open manuscript', str(exc))
            return
        source = text
        title.set(Path(path).stem)
        author.set('')
        listing.delete(0,tk.END)
        for i,c in enumerate(book[:-1],1):
            listing.insert(tk.END, f'  {i:>3}    {c["title"]}   ·   {c["words"]:,} words')
        listing.selection_set(0)
        status.set(f'{len(book)} chapters   /   {sum(c["words"] for c in book):,} words   /   Still local')
        start.configure(state='normal')

    def poll():
        nonlocal busy
        try:
            ok, message = events.get_nowait()
        except Empty:
            root.after(300,poll)
            return
        busy = False
        for w in (start, browse):
            w.configure(state='normal')
        if ok:
            status.set('Review saved. Open the HTML file again at any time.')
            webbrowser.open(message.as_uri())
        else:
            status.set('Review stopped.')
            messagebox.showerror('Cutline',message)

    def begin():
        nonlocal busy
        focus = [int(i)+1 for i in listing.curselection()]
        if not focus:
            messagebox.showinfo('Select chapters','Select one or more chapters to test.')
            return
        via = provider.get()
        if via=='subq' and not os.environ.get('SUBQ_API_KEY'):
            messagebox.showinfo('Missing key','Set SUBQ_API_KEY in your environment and reopen Cutline.')
            return
        out = filedialog.askdirectory(title='Choose where to save a new private review folder')
        if not out:
            return
        name = 'OpenCode (Savant free)' if via=='opencode' else 'SubQ API (your key)'
        if not messagebox.askokcancel('Send to Savant?',
                f'Send the complete manuscript to {name} in one request?\n\n'
                'Only continue if you have permission to share this text. Provider limits, retention and charges may apply. '
                'OpenCode can store local session history. The output folder will include the book and model response.'):
            return
        busy = True
        start.configure(state='disabled')
        browse.configure(state='disabled')
        status.set('Reading the whole book with Savant. This can take several minutes…')
        name, writer, text = title.get() or 'Untitled', author.get(), source

        def worker():
            target = None
            try:
                receipt = run(text,via,focus,4)
                target = Path(tempfile.mkdtemp(prefix='cutline-',dir=out))
                (target/'run.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf8')
                (target/'book.md').write_bytes(text.encode())
                page = target/'index.html'
                page.write_bytes(build_desk(text,receipt,name,writer).encode())
                events.put((True,page.resolve()))
            except Exception as error:
                events.put((False,str(error)+(f'\nReview files: {target}' if target else '')))
        threading.Thread(target=worker,daemon=True).start()
        root.after(300,poll)

    ttk.Label(panel,text='Cutline',font=('Georgia',27,'bold')).grid(row=0,column=0,sticky='w')
    browse=ttk.Button(panel,text='Open manuscript…',command=choose)
    browse.grid(row=0,column=1,sticky='e')
    ttk.Label(panel,textvariable=status,wraplength=490).grid(row=1,columnspan=2,sticky='w',pady=(10,18))
    fields=ttk.Frame(panel)
    fields.grid(row=2,columnspan=2,sticky='ew')
    fields.columnconfigure((0,1),weight=1)
    for col,(caption,var) in enumerate((('Book title',title),('Author (optional)',author))):
        ttk.Label(fields,text=caption).grid(row=0,column=col,sticky='w')
        ttk.Entry(fields,textvariable=var).grid(row=1,column=col,padx=(0,10),pady=5,sticky='ew')
    ttk.Label(panel,text='Chapters to test independently',font=('TkDefaultFont',11,'bold')).grid(row=3,columnspan=2,sticky='w',pady=(16,2))
    ttk.Label(panel,text='Click to select or deselect. The final chapter has no later scenes.').grid(row=4,columnspan=2,sticky='w',pady=(0,8))
    listing=tk.Listbox(panel,selectmode='multiple',exportselection=False,selectbackground='#0c5555',
                       activestyle='none',font=('TkDefaultFont',11),height=8,bd=1)
    listing.grid(row=5,columnspan=2,sticky='nsew')
    scrollbar=ttk.Scrollbar(panel,orient='vertical',command=listing.yview)
    scrollbar.grid(row=5,column=2,sticky='ns')
    listing.configure(yscrollcommand=scrollbar.set)
    ttk.Radiobutton(panel,text='OpenCode v2 · Savant Free',value='opencode',variable=provider).grid(row=6,column=0,sticky='w',pady=16)
    ttk.Radiobutton(panel,text='SubQ API · your key',value='subq',variable=provider).grid(row=6,column=1,sticky='w')
    ttk.Label(panel,text='One complete manuscript goes to your chosen provider after confirmation. '
                         'Use only text you have permission to share.',wraplength=480).grid(row=7,columnspan=2,sticky='w')
    start=ttk.Button(panel,text='Review with Savant…',state='disabled',command=begin)
    start.grid(row=8,columnspan=2,sticky='ew',ipady=6,pady=(18,0))
    def close():
        if not busy or messagebox.askokcancel('Review running','Closing now discards the result. A request in progress may still be billed.'):
            root.destroy()
    root.protocol('WM_DELETE_WINDOW',close)
    root.mainloop()


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pack',type=Path,help='Bundle --folder as a single offline HTML instead of opening the picker.')
    parser.add_argument('--folder',type=Path,default=ROOT/'web')
    args=parser.parse_args()
    if args.pack:
        with args.pack.open('xb') as out:
            out.write(standalone(args.folder).encode())
    else:
        picker()
