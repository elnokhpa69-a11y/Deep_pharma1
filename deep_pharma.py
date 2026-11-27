# -*- coding: utf-8 -*-
"""
Deep Pharma - Single Pharmacy Management
Compatible target: Windows 7/8/10/11 (32-bit build requires 32-bit Python 3.8)
Local SQLite database; no internet required.
"""
import os, sys, sqlite3, datetime, shutil, tkinter as tk
from tkinter import ttk, messagebox, filedialog

APP_NAME = "Deep Pharma"
DB_NAME = "deep_pharma.db"

def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.path.join(app_dir(), DB_NAME)

def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            barcode TEXT UNIQUE, name TEXT NOT NULL, unit TEXT DEFAULT 'علبة',
            purchase_price REAL DEFAULT 0, sale_price REAL DEFAULT 0,
            qty REAL DEFAULT 0, min_qty REAL DEFAULT 0, expiry TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS parties(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            kind TEXT NOT NULL, phone TEXT DEFAULT '', balance REAL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS invoices(
            id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,
            party_id INTEGER, date TEXT NOT NULL, total REAL DEFAULT 0,
            paid REAL DEFAULT 0, notes TEXT DEFAULT '',
            FOREIGN KEY(party_id) REFERENCES parties(id)
        );
        CREATE TABLE IF NOT EXISTS invoice_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT, invoice_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL, qty REAL NOT NULL, price REAL NOT NULL,
            discount REAL DEFAULT 0, line_total REAL NOT NULL,
            FOREIGN KEY(invoice_id) REFERENCES invoices(id),
            FOREIGN KEY(product_id) REFERENCES products(id)
        );
        CREATE TABLE IF NOT EXISTS cash(
            id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT NOT NULL,
            description TEXT NOT NULL, income REAL DEFAULT 0, expense REAL DEFAULT 0
        );
        """)

class DeepPharma(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME + " | إدارة الصيدلية")
        self.geometry("1120x700")
        self.minsize(900, 600)
        self.configure(bg="#f3f6fa")
        self.style = ttk.Style(self)
        try: self.style.theme_use("clam")
        except: pass
        self.style.configure("Treeview", rowheight=28, font=("Tahoma", 10))
        self.style.configure("Treeview.Heading", font=("Tahoma", 10, "bold"))
        self.style.configure("TButton", font=("Tahoma", 10), padding=6)
        self.style.configure("TLabel", font=("Tahoma", 10))
        self.style.configure("Title.TLabel", font=("Tahoma", 18, "bold"), foreground="#17365d")
        self.build()
        self.refresh_all()

    def build(self):
        top = tk.Frame(self, bg="#17365d", height=68)
        top.pack(fill="x")
        tk.Label(top, text="Deep Pharma", bg="#17365d", fg="white",
                 font=("Tahoma", 20, "bold")).pack(side="right", padx=22, pady=12)
        tk.Label(top, text="نظام إدارة صيدلية واحدة - يعمل دون إنترنت",
                 bg="#17365d", fg="#dce6f1", font=("Tahoma", 10)).pack(side="left", padx=20)
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=12)
        self.home = ttk.Frame(self.tabs); self.tabs.add(self.home, text="الرئيسية")
        self.products_tab = ttk.Frame(self.tabs); self.tabs.add(self.products_tab, text="الأصناف والمخزون")
        self.parties_tab = ttk.Frame(self.tabs); self.tabs.add(self.parties_tab, text="العملاء والموردون")
        self.sales_tab = ttk.Frame(self.tabs); self.tabs.add(self.sales_tab, text="فاتورة بيع")
        self.buy_tab = ttk.Frame(self.tabs); self.tabs.add(self.buy_tab, text="فاتورة شراء")
        self.reports_tab = ttk.Frame(self.tabs); self.tabs.add(self.reports_tab, text="التقارير")
        self.backup_tab = ttk.Frame(self.tabs); self.tabs.add(self.backup_tab, text="النسخ الاحتياطي")
        self.build_home(); self.build_products(); self.build_parties()
        self.build_invoice(self.sales_tab, "بيع"); self.build_invoice(self.buy_tab, "شراء")
        self.build_reports(); self.build_backup()

    def heading(self, parent, text):
        ttk.Label(parent, text=text, style="Title.TLabel").pack(anchor="e", padx=12, pady=12)

    def build_home(self):
        self.heading(self.home, "لوحة متابعة الصيدلية")
        self.stats = tk.Frame(self.home, bg="#f3f6fa")
        self.stats.pack(fill="x", padx=10, pady=15)
        self.stat_labels = {}
        for key, title in [("products","عدد الأصناف"),("stock","قيمة المخزون"),("sales","مبيعات اليوم"),("low","أصناف قاربت على النفاد")]:
            card=tk.Frame(self.stats,bg="white",bd=1,relief="solid",padx=20,pady=18)
            card.pack(side="right",expand=True,fill="x",padx=6)
            tk.Label(card,text=title,bg="white",fg="#52657a",font=("Tahoma",10)).pack()
            v=tk.Label(card,text="0",bg="white",fg="#17365d",font=("Tahoma",18,"bold"))
            v.pack(pady=8); self.stat_labels[key]=v
        ttk.Label(self.home,text="ابدأ بإضافة الأصناف ثم استخدم فواتير البيع والشراء.",
                  font=("Tahoma",11)).pack(anchor="e",padx=20,pady=20)

    def build_products(self):
        self.heading(self.products_tab, "إدارة الأصناف والمخزون")
        form=ttk.Frame(self.products_tab); form.pack(fill="x",padx=10)
        self.pvars={k:tk.StringVar() for k in ["barcode","name","unit","buy","sell","qty","min","expiry"]}
        fields=[("الباركود","barcode"),("اسم الصنف","name"),("الوحدة","unit"),("سعر الشراء","buy"),
                ("سعر البيع","sell"),("الرصيد","qty"),("حد التنبيه","min"),("الصلاحية YYYY-MM-DD","expiry")]
        for i,(lab,key) in enumerate(fields):
            box=ttk.Frame(form); box.grid(row=i//4,column=i%4,padx=6,pady=5,sticky="ew")
            ttk.Label(box,text=lab).pack(anchor="e")
            ttk.Entry(box,textvariable=self.pvars[key],width=24,justify="right").pack()
            form.columnconfigure(i%4,weight=1)
        btns=ttk.Frame(self.products_tab); btns.pack(fill="x",padx=10,pady=8)
        ttk.Button(btns,text="حفظ الصنف",command=self.save_product).pack(side="right",padx=4)
        ttk.Button(btns,text="تفريغ الحقول",command=self.clear_product).pack(side="right",padx=4)
        ttk.Button(btns,text="حذف المحدد",command=self.delete_product).pack(side="left",padx=4)
        self.product_tree=self.tree(self.products_tab,("id","barcode","name","unit","buy","sell","qty","min","expiry"),
            ("ID","الباركود","الصنف","الوحدة","شراء","بيع","الرصيد","حد التنبيه","الصلاحية"))
        self.product_tree.bind("<<TreeviewSelect>>",self.select_product)

    def tree(self,parent,keys,heads):
        wrap=ttk.Frame(parent); wrap.pack(fill="both",expand=True,padx=10,pady=8)
        t=ttk.Treeview(wrap,columns=keys,show="headings")
        for k,h in zip(keys,heads):
            t.heading(k,text=h); t.column(k,width=110,anchor="center")
        sy=ttk.Scrollbar(wrap,orient="vertical",command=t.yview); t.configure(yscrollcommand=sy.set)
        t.pack(side="left",fill="both",expand=True); sy.pack(side="right",fill="y")
        return t

    def save_product(self):
        v={k:x.get().strip() for k,x in self.pvars.items()}
        if not v["name"]: return messagebox.showwarning("تنبيه","اكتب اسم الصنف")
        try:
            nums=[float(v[x] or 0) for x in ("buy","sell","qty","min")]
            with connect() as c:
                c.execute("""INSERT INTO products(barcode,name,unit,purchase_price,sale_price,qty,min_qty,expiry)
                VALUES(?,?,?,?,?,?,?,?)""",(v["barcode"] or None,v["name"],v["unit"] or "علبة",*nums,v["expiry"]))
            self.clear_product(); self.refresh_all()
        except sqlite3.IntegrityError: messagebox.showerror("خطأ","الباركود مستخدم بالفعل")
        except ValueError: messagebox.showerror("خطأ","راجع الأسعار والكميات؛ يجب أن تكون أرقامًا")

    def clear_product(self):
        for x in self.pvars.values(): x.set("")
    def select_product(self,event=None):
        sel=self.product_tree.selection()
        if not sel:return
        row=self.product_tree.item(sel[0],"values")
        for k,val in zip(self.pvars.keys(),row[1:]): self.pvars[k].set(val)
    def delete_product(self):
        sel=self.product_tree.selection()
        if not sel:return
        pid=self.product_tree.item(sel[0],"values")[0]
        if messagebox.askyesno("تأكيد","حذف الصنف المحدد؟"):
            with connect() as c:
                try:c.execute("DELETE FROM products WHERE id=?",(pid,))
                except sqlite3.IntegrityError: return messagebox.showerror("تعذر الحذف","الصنف مرتبط بفواتير سابقة")
            self.refresh_all()

    def build_parties(self):
        self.heading(self.parties_tab,"العملاء والموردون")
        f=ttk.Frame(self.parties_tab); f.pack(fill="x",padx=12)
        self.party_name=tk.StringVar(); self.party_phone=tk.StringVar(); self.party_kind=tk.StringVar(value="مورد")
        for label,var in [("الاسم",self.party_name),("الهاتف",self.party_phone)]:
            b=ttk.Frame(f); b.pack(side="right",padx=8); ttk.Label(b,text=label).pack(anchor="e"); ttk.Entry(b,textvariable=var,width=25,justify="right").pack()
        b=ttk.Frame(f); b.pack(side="right",padx=8); ttk.Label(b,text="النوع").pack(anchor="e")
        ttk.Combobox(b,textvariable=self.party_kind,values=["مورد","عميل"],state="readonly",width=12).pack()
        ttk.Button(f,text="إضافة",command=self.save_party).pack(side="right",padx=8,pady=18)
        self.party_tree=self.tree(self.parties_tab,("id","name","kind","phone","balance"),("ID","الاسم","النوع","الهاتف","الرصيد"))

    def save_party(self):
        name=self.party_name.get().strip()
        if not name:return messagebox.showwarning("تنبيه","اكتب الاسم")
        with connect() as c:c.execute("INSERT INTO parties(name,kind,phone) VALUES(?,?,?)",(name,self.party_kind.get(),self.party_phone.get().strip()))
        self.party_name.set("");self.party_phone.set("");self.refresh_all()

    def build_invoice(self,parent,kind):
        self.heading(parent,"فاتورة "+kind)
        f=ttk.Frame(parent); f.pack(fill="x",padx=10)
        setattr(self,"inv_"+kind+"_product",tk.StringVar())
        setattr(self,"inv_"+kind+"_qty",tk.StringVar(value="1"))
        setattr(self,"inv_"+kind+"_price",tk.StringVar())
        setattr(self,"inv_"+kind+"_party",tk.StringVar())
        ttk.Label(f,text="الصنف").pack(side="right",padx=4)
        cb=ttk.Combobox(f,textvariable=getattr(self,"inv_"+kind+"_product"),width=28,state="readonly")
        cb.pack(side="right",padx=4); setattr(self,"cb_"+kind,cb)
        ttk.Label(f,text="الكمية").pack(side="right",padx=4)
        ttk.Entry(f,textvariable=getattr(self,"inv_"+kind+"_qty"),width=8,justify="center").pack(side="right")
        ttk.Label(f,text="السعر").pack(side="right",padx=4)
        ttk.Entry(f,textvariable=getattr(self,"inv_"+kind+"_price"),width=10,justify="center").pack(side="right")
        ttk.Label(f,text=("العميل" if kind=="بيع" else "المورد")).pack(side="right",padx=4)
        p=ttk.Combobox(f,textvariable=getattr(self,"inv_"+kind+"_party"),width=20,state="readonly")
        p.pack(side="right",padx=4); setattr(self,"partycb_"+kind,p)
        cb.bind("<<ComboboxSelected>>",lambda e,k=kind:self.fill_price(k))
        ttk.Button(f,text="إضافة للفاتورة",command=lambda k=kind:self.add_line(k)).pack(side="right",padx=6)
        cols=("product","qty","price","total")
        t=self.tree(parent,cols,("الصنف","الكمية","السعر","الإجمالي"))
        setattr(self,"lines_"+kind,[])
        setattr(self,"tree_"+kind,t)
        bottom=ttk.Frame(parent);bottom.pack(fill="x",padx=12,pady=8)
        total=tk.StringVar(value="0.00");setattr(self,"total_"+kind,total)
        ttk.Label(bottom,text="الإجمالي:").pack(side="right")
        ttk.Label(bottom,textvariable=total,font=("Tahoma",13,"bold")).pack(side="right",padx=8)
        ttk.Button(bottom,text="حفظ الفاتورة",command=lambda k=kind:self.save_invoice(k)).pack(side="left",padx=5)
        ttk.Button(bottom,text="فاتورة جديدة",command=lambda k=kind:self.clear_invoice(k)).pack(side="left",padx=5)

    def fill_price(self,kind):
        name=getattr(self,"inv_"+kind+"_product").get()
        with connect() as c:r=c.execute("SELECT * FROM products WHERE name=?",(name,)).fetchone()
        if r:getattr(self,"inv_"+kind+"_price").set(str(r["sale_price"] if kind=="بيع" else r["purchase_price"]))

    def add_line(self,kind):
        name=getattr(self,"inv_"+kind+"_product").get()
        try:q=float(getattr(self,"inv_"+kind+"_qty").get());p=float(getattr(self,"inv_"+kind+"_price").get())
        except:return messagebox.showerror("خطأ","أدخل كمية وسعرًا صحيحين")
        if not name or q<=0 or p<0:return messagebox.showwarning("تنبيه","اختر صنفًا وأدخل كمية صحيحة")
        with connect() as c:r=c.execute("SELECT id,qty FROM products WHERE name=?",(name,)).fetchone()
        if kind=="بيع" and q>r["qty"]:return messagebox.showerror("مخزون غير كافٍ",f"الرصيد المتاح: {r['qty']}")
        lines=getattr(self,"lines_"+kind); lines.append((r["id"],name,q,p))
        t=getattr(self,"tree_"+kind);t.insert("","end",values=(name,q,f"{p:.2f}",f"{q*p:.2f}"))
        getattr(self,"total_"+kind).set(f"{sum(x[2]*x[3] for x in lines):.2f}")

    def clear_invoice(self,kind):
        getattr(self,"lines_"+kind).clear()
        t=getattr(self,"tree_"+kind)
        for x in t.get_children():t.delete(x)
        getattr(self,"total_"+kind).set("0.00")
        getattr(self,"inv_"+kind+"_qty").set("1")
        getattr(self,"inv_"+kind+"_price").set("")

    def save_invoice(self,kind):
        lines=getattr(self,"lines_"+kind)
        if not lines:return messagebox.showwarning("تنبيه","الفاتورة فارغة")
        party_name=getattr(self,"inv_"+kind+"_party").get()
        party_id=None
        if party_name:
            with connect() as c:
                pr=c.execute("SELECT id FROM parties WHERE name=?",(party_name,)).fetchone()
                if pr:party_id=pr["id"]
        total=sum(q*p for _,_,q,p in lines)
        typ="sale" if kind=="بيع" else "purchase"
        try:
            with connect() as c:
                cur=c.execute("INSERT INTO invoices(kind,party_id,date,total,paid) VALUES(?,?,?,?,?)",
                              (typ,party_id,datetime.date.today().isoformat(),total, total if kind=="بيع" else 0))
                iid=cur.lastrowid
                for pid,name,q,p in lines:
                    pr=c.execute("SELECT qty FROM products WHERE id=?",(pid,)).fetchone()
                    if kind=="بيع" and q>pr["qty"]:raise ValueError("المخزون تغير وأصبح غير كافٍ")
                    c.execute("INSERT INTO invoice_items(invoice_id,product_id,qty,price,line_total) VALUES(?,?,?,?,?)",(iid,pid,q,p,q*p))
                    c.execute("UPDATE products SET qty=qty+? WHERE id=?",(q if kind=="شراء" else -q,pid))
                if party_id and kind=="شراء":
                    c.execute("UPDATE parties SET balance=balance+? WHERE id=?",(total,party_id))
                if party_id and kind=="بيع":
                    c.execute("UPDATE parties SET balance=balance+? WHERE id=?",(0,party_id))
                c.execute("INSERT INTO cash(date,description,income,expense) VALUES(?,?,?,?)",
                          (datetime.date.today().isoformat(),"فاتورة "+kind,total if kind=="بيع" else 0,total if kind=="شراء" else 0))
            self.clear_invoice(kind);self.refresh_all()
            messagebox.showinfo("تم","تم حفظ الفاتورة وتحديث المخزون")
        except Exception as e:messagebox.showerror("تعذر الحفظ",str(e))

    def build_reports(self):
        self.heading(self.reports_tab,"التقارير")
        ttk.Button(self.reports_tab,text="تحديث التقارير",command=self.refresh_reports).pack(anchor="e",padx=12)
        self.report_text=tk.Text(self.reports_tab,height=22,font=("Tahoma",12),wrap="word")
        self.report_text.pack(fill="both",expand=True,padx=12,pady=10)

    def refresh_reports(self):
        with connect() as c:
            sales=c.execute("SELECT COALESCE(SUM(total),0) n FROM invoices WHERE kind='sale'").fetchone()["n"]
            buys=c.execute("SELECT COALESCE(SUM(total),0) n FROM invoices WHERE kind='purchase'").fetchone()["n"]
            today=c.execute("SELECT COALESCE(SUM(total),0) n FROM invoices WHERE kind='sale' AND date=?",(datetime.date.today().isoformat(),)).fetchone()["n"]
            cash=c.execute("SELECT COALESCE(SUM(income-expense),0) n FROM cash").fetchone()["n"]
            low=c.execute("SELECT name,qty,min_qty FROM products WHERE qty<=min_qty ORDER BY name").fetchall()
        self.report_text.delete("1.0","end")
        self.report_text.insert("end",f"إجمالي المبيعات: {sales:.2f}\nإجمالي المشتريات: {buys:.2f}\nمبيعات اليوم: {today:.2f}\nصافي حركة الخزينة المسجلة: {cash:.2f}\n\nأصناف وصلت إلى حد التنبيه:\n")
        for r in low:self.report_text.insert("end",f"- {r['name']} | الرصيد {r['qty']} | الحد {r['min_qty']}\n")

    def build_backup(self):
        self.heading(self.backup_tab,"النسخ الاحتياطي")
        ttk.Label(self.backup_tab,text="احفظ نسخة من قاعدة البيانات على فلاشة أو مكان آمن.").pack(anchor="e",padx=16,pady=8)
        ttk.Button(self.backup_tab,text="إنشاء نسخة احتياطية",command=self.backup).pack(anchor="e",padx=16,pady=8)
        ttk.Button(self.backup_tab,text="استعادة نسخة احتياطية",command=self.restore).pack(anchor="e",padx=16,pady=8)
        ttk.Label(self.backup_tab,text="تنبيه: الاستعادة تستبدل البيانات الحالية.").pack(anchor="e",padx=16,pady=8)

    def backup(self):
        dest=filedialog.asksaveasfilename(defaultextension=".db",filetypes=[("Database","*.db")],initialfile="DeepPharma_Backup.db")
        if dest:
            try:shutil.copy2(DB_PATH,dest);messagebox.showinfo("تم","تم إنشاء النسخة الاحتياطية")
            except Exception as e:messagebox.showerror("خطأ",str(e))
    def restore(self):
        src=filedialog.askopenfilename(filetypes=[("Database","*.db")])
        if src and messagebox.askyesno("تأكيد","سيتم استبدال قاعدة البيانات الحالية. هل تريد المتابعة؟"):
            try:
                shutil.copy2(src,DB_PATH);self.refresh_all();messagebox.showinfo("تم","تمت الاستعادة")
            except Exception as e:messagebox.showerror("خطأ",str(e))

    def refresh_all(self):
        with connect() as c:
            rows=c.execute("SELECT * FROM products ORDER BY name").fetchall()
            parties=c.execute("SELECT * FROM parties ORDER BY name").fetchall()
            product_names=[r["name"] for r in rows]
            supplier_names=[r["name"] for r in parties if r["kind"]=="مورد"]
            customer_names=[r["name"] for r in parties if r["kind"]=="عميل"]
            for k in ["بيع","شراء"]:
                getattr(self,"cb_"+k)["values"]=product_names
                getattr(self,"partycb_"+k)["values"]=customer_names if k=="بيع" else supplier_names
            for x in self.product_tree.get_children():self.product_tree.delete(x)
            for r in rows:self.product_tree.insert("","end",values=(r["id"],r["barcode"] or "",r["name"],r["unit"],r["purchase_price"],r["sale_price"],r["qty"],r["min_qty"],r["expiry"]))
            for x in self.party_tree.get_children():self.party_tree.delete(x)
            for r in parties:self.party_tree.insert("","end",values=(r["id"],r["name"],r["kind"],r["phone"],f"{r['balance']:.2f}"))
            stock=sum(r["qty"]*r["purchase_price"] for r in rows)
            today=c.execute("SELECT COALESCE(SUM(total),0) n FROM invoices WHERE kind='sale' AND date=?",(datetime.date.today().isoformat(),)).fetchone()["n"]
            low=sum(1 for r in rows if r["qty"]<=r["min_qty"])
            self.stat_labels["products"].config(text=str(len(rows)))
            self.stat_labels["stock"].config(text=f"{stock:.2f}")
            self.stat_labels["sales"].config(text=f"{today:.2f}")
            self.stat_labels["low"].config(text=str(low))
        self.refresh_reports()

if __name__ == "__main__":
    init_db()
    DeepPharma().mainloop()
