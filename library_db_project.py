import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import simpledialog
import sqlite3
import datetime

# --- Database Setup ---
DB_NAME = 'library.db'

def get_db_conn():
    """Establishes and returns a database connection."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row # Allows accessing columns by name
    return conn

def init_db():
    """Initializes the database and creates tables if they don't exist."""
    conn = get_db_conn()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY,
        password TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('librarian', 'member'))
    )
    ''')
    
    # Create books table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS books (
        book_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        total_copies INTEGER NOT NULL,
        available INTEGER NOT NULL
    )
    ''')
    
    # Create checkouts table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS checkouts (
        checkout_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        book_id TEXT NOT NULL,
        checkout_date TEXT NOT NULL,
        due_date TEXT NOT NULL,
        FOREIGN KEY (username) REFERENCES users (username),
        FOREIGN KEY (book_id) REFERENCES books (book_id)
    )
    ''')
    
    # --- Add Default Data (if not present) ---
    try:
        # Add default librarian
        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                       ('suman_lib', 'pass123', 'librarian'))
    except sqlite3.IntegrityError:
        pass # User already exists
        
    try:
        # Add default members
        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                       ('Gurwinder', 'pass123', 'member'))
        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                       ('gautami', 'pass123', 'member'))
    except sqlite3.IntegrityError:
        pass # Users already exist

    try:
        # Add default books
        cursor.execute("INSERT INTO books (book_id, title, author, total_copies, available) VALUES (?, ?, ?, ?, ?)",
                       ('B1001', 'The Great Gatsby', 'F. Scott Fitzgerald', 3, 3))
        cursor.execute("INSERT INTO books (book_id, title, author, total_copies, available) VALUES (?, ?, ?, ?, ?)",
                       ('B1002', '1984', 'George Orwell', 2, 2))
        cursor.execute("INSERT INTO books (book_id, title, author, total_copies, available) VALUES (?, ?, ?, ?, ?)",
                       ('B1003', 'To Kill a Mockingbird', 'Harper Lee', 4, 4))
    except sqlite3.IntegrityError:
        pass # Books already exist
        
    conn.commit()
    conn.close()

# --- Main Application Class ---

class LibraryApp(tk.Tk):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.title("Advanced Library Management System")
        self.geometry("1024x768")
        
        self.current_user = None
        self.current_role = None

        self.setup_styles()

        container = ttk.Frame(self, padding=10)
        container.pack(side="top", fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        for F in (LoginFrame, MemberFrame, LibrarianFrame):
            page_name = F.__name__
            frame = F(parent=container, controller=self)
            self.frames[page_name] = frame
            frame.grid(row=0, column=0, sticky="nsew")
        
        self.show_frame("LoginFrame")

    def setup_styles(self):
        """Configures the visual style for the application."""
        style = ttk.Style(self)
        style.theme_use('clam') # Use a theme that is easy to configure

        # --- Define Colors ---
        PRIMARY = '#3A5F82' # Deep, dusty blue
        ACCENT = '#40A0A0' # Teal
        BG_LIGHT = '#F5F5F5' # Light grey background
        BG_WHITE = '#FFFFFF' # White card background
        TEXT_COLOR = '#333333'
        TEXT_LIGHT = '#FFFFFF'

        # --- Define Fonts ---
        TITLE_FONT = ("Arial", 20, 'bold')
        SUB_FONT = ("Arial", 12, 'bold')
        BODY_FONT = ("Arial", 11)
        BTN_FONT = ("Arial", 10, 'bold')

        # --- Configure Root Window ---
        self.configure(bg=BG_LIGHT)

        # --- Configure Widgets ---
        style.configure('TFrame', background=BG_LIGHT)
        style.configure('Container.TFrame', background=BG_WHITE, borderwidth=1, relief='solid', bordercolor='#DDDDDD')
        
        style.configure('TLabel', background=BG_LIGHT, foreground=TEXT_COLOR, font=BODY_FONT)
        style.configure('Title.TLabel', background=BG_LIGHT, foreground=PRIMARY, font=TITLE_FONT)
        style.configure('Sub.TLabel', background=BG_WHITE, foreground=PRIMARY, font=SUB_FONT)
        style.configure('Card.TLabel', background=BG_WHITE, foreground=TEXT_COLOR, font=BODY_FONT)

        # Standard Button
        style.configure('TButton', font=BTN_FONT, padding=[10, 5], borderwidth=0)
        style.map('TButton',
                  background=[('!active', PRIMARY), ('pressed', PRIMARY), ('active', '#335270')],
                  foreground=[('!disabled', TEXT_LIGHT)])

        # Accent Button (for primary actions)
        style.configure('Accent.TButton', font=BTN_FONT, padding=[10, 5], borderwidth=0)
        style.map('Accent.TButton',
                  background=[('!active', ACCENT), ('pressed', ACCENT), ('active', '#368A8A')],
                  foreground=[('!disabled', TEXT_LIGHT)])

        # Entry
        style.configure('TEntry', font=BODY_FONT, padding=5, borderwidth=1, relief='solid', bordercolor='#CCCCCC', fieldbackground=BG_WHITE)

        # Treeview (for our tables)
        style.configure('Treeview', rowheight=25, font=BODY_FONT, fieldbackground=BG_WHITE)
        style.configure('Treeview.Heading', font=BTN_FONT, background=PRIMARY, foreground=TEXT_LIGHT, borderwidth=0, relief='flat')
        style.map('Treeview.Heading',
                  background=[('!active', PRIMARY), ('pressed', PRIMARY), ('active', PRIMARY)])
        style.map('Treeview', background=[('selected', ACCENT)], foreground=[('selected', TEXT_LIGHT)])


    def show_frame(self, page_name):
        frame = self.frames[page_name]
        
        if hasattr(frame, 'refresh_data'):
            frame.refresh_data()
            
        frame.tkraise()
        
    def logout(self):
        self.current_user = None
        self.current_role = None
        self.show_frame("LoginFrame")

# --- Login Page ---

class LoginFrame(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=20)
        self.controller = controller
        
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        login_container = ttk.Frame(self, padding=40, style='Container.TFrame')
        login_container.grid(row=0, column=0)
        
        title = ttk.Label(self, text="Library Management System", style='Title.TLabel')
        title.grid(row=0, column=0, pady=(0, 40), sticky='n')

        # Username
        user_label = ttk.Label(login_container, text="Username:", style='Card.TLabel')
        user_label.grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.user_entry = ttk.Entry(login_container, width=30)
        self.user_entry.grid(row=1, column=1, sticky="w", padx=5, pady=5)
        
        # Password
        pass_label = ttk.Label(login_container, text="Password:", style='Card.TLabel')
        pass_label.grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.pass_entry = ttk.Entry(login_container, show="*", width=30)
        self.pass_entry.grid(row=2, column=1, sticky="w", padx=5, pady=5)
        
        # Login Button
        login_button = ttk.Button(login_container, text="Login", command=self.attempt_login, style='Accent.TButton')
        login_button.grid(row=3, column=0, columnspan=2, pady=20)

        # Hint
        hint_label = ttk.Label(login_container, text="(Default logins: 'suman_lib', 'gautami', 'Gurwinder' | password 'pass123')", justify="center", style='Card.TLabel')
        hint_label.grid(row=4, column=0, columnspan=2, pady=5, sticky="s")
        
    def attempt_login(self):
        username = self.user_entry.get()
        password = self.pass_entry.get()

        conn = get_db_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password))
        user = cursor.fetchone()
        conn.close()
        
        if user:
            self.controller.current_user = user['username']
            self.controller.current_role = user['role']
            messagebox.showinfo("Login Success", f"Welcome, {user['username']}!")
            
            self.user_entry.delete(0, 'end')
            self.pass_entry.delete(0, 'end')
            
            if user['role'] == 'member':
                self.controller.show_frame("MemberFrame")
            elif user['role'] == 'librarian':
                self.controller.show_frame("LibrarianFrame")
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")

# --- Member Page ---

class MemberFrame(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=10)
        self.controller = controller
        
        self.columnconfigure(1, weight=3) # Available books
        self.columnconfigure(2, weight=2) # My books
        self.rowconfigure(3, weight=1) 

        self.welcome_label = ttk.Label(self, text="Member Dashboard", style='Title.TLabel')
        self.welcome_label.grid(row=0, column=0, columnspan=3, pady=10, padx=5, sticky="w")
        
        # --- Left Action Panel ---
        action_frame = ttk.Frame(self, padding=20, style='Container.TFrame')
        action_frame.grid(row=1, column=0, rowspan=3, sticky="nsw", padx=10, pady=5)
        
        ttk.Button(action_frame, text="View My Books", command=self.view_my_books).pack(fill="x", pady=5)
        ttk.Button(action_frame, text="Return Selected", command=self.return_book, style='Accent.TButton').pack(fill="x", pady=5)
        ttk.Separator(action_frame, orient='horizontal').pack(fill='x', pady=20)
        ttk.Button(action_frame, text="Check Out Selected", command=self.check_out_book, style='Accent.TButton').pack(fill="x", pady=5)
        ttk.Separator(action_frame, orient='horizontal').pack(fill='x', pady=20)
        ttk.Button(action_frame, text="Logout", command=self.controller.logout).pack(fill="x", pady=5, side="bottom")
        
        # --- Book List and Search ---
        books_frame = ttk.Frame(self, padding=20, style='Container.TFrame')
        books_frame.grid(row=1, column=1, rowspan=3, sticky="nsew", padx=10, pady=5)
        books_frame.rowconfigure(2, weight=1)
        books_frame.columnconfigure(0, weight=1)

        ttk.Label(books_frame, text="Available Books", style='Sub.TLabel').grid(row=0, column=0, sticky="w", pady=(0,10))
        
        search_frame = ttk.Frame(books_frame, style='Card.TFrame')
        search_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.search_entry = ttk.Entry(search_frame, width=40)
        self.search_entry.pack(side="left", fill="x", expand=True, ipady=2)
        self.search_button = ttk.Button(search_frame, text="Search", command=self.search_books)
        self.search_button.pack(side="left", padx=5)
        self.clear_search_button = ttk.Button(search_frame, text="Clear", command=self.view_all_books)
        self.clear_search_button.pack(side="left")

        # Treeview for all books
        tree_frame = ttk.Frame(books_frame)
        tree_frame.grid(row=2, column=0, sticky="nsew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        self.book_cols = ('book_id', 'title', 'author', 'available')
        self.book_tree = ttk.Treeview(tree_frame, columns=self.book_cols, show='headings', height=10, selectmode='browse')
        
        self.book_tree.heading('book_id', text='ID')
        self.book_tree.column('book_id', width=60, stretch=False)
        self.book_tree.heading('title', text='Title')
        self.book_tree.column('title', width=200)
        self.book_tree.heading('author', text='Author')
        self.book_tree.column('author', width=150)
        self.book_tree.heading('available', text='Available')
        self.book_tree.column('available', width=60, stretch=False, anchor='center')

        self.book_tree.grid(row=0, column=0, sticky="nsew")
        book_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.book_tree.yview)
        self.book_tree.configure(yscrollcommand=book_scroll.set)
        book_scroll.grid(row=0, column=1, sticky="ns")
        
        self.book_tree.bind('<<TreeviewSelect>>', self.on_book_select)
        
        # --- My Books List ---
        my_books_frame = ttk.Frame(self, padding=20, style='Container.TFrame')
        my_books_frame.grid(row=1, column=2, rowspan=3, sticky="nsew", padx=10, pady=5)
        my_books_frame.rowconfigure(1, weight=1)
        my_books_frame.columnconfigure(0, weight=1)

        ttk.Label(my_books_frame, text="My Checked-Out Books", style='Sub.TLabel').grid(row=0, column=0, sticky="w", pady=(0,10))
        
        # Treeview for my books
        my_tree_frame = ttk.Frame(my_books_frame)
        my_tree_frame.grid(row=1, column=0, sticky="nsew")
        my_tree_frame.rowconfigure(0, weight=1)
        my_tree_frame.columnconfigure(0, weight=1)
        
        self.my_book_cols = ('book_id', 'title', 'due_date')
        self.my_books_tree = ttk.Treeview(my_tree_frame, columns=self.my_book_cols, show='headings', height=10, selectmode='browse')

        self.my_books_tree.heading('book_id', text='ID')
        self.my_books_tree.column('book_id', width=60, stretch=False)
        self.my_books_tree.heading('title', text='Title')
        self.my_books_tree.column('title', width=150)
        self.my_books_tree.heading('due_date', text='Due Date')
        self.my_books_tree.column('due_date', width=100, anchor='center')

        self.my_books_tree.grid(row=0, column=0, sticky="nsew")
        my_book_scroll = ttk.Scrollbar(my_tree_frame, orient="vertical", command=self.my_books_tree.yview)
        self.my_books_tree.configure(yscrollcommand=my_book_scroll.set)
        my_book_scroll.grid(row=0, column=1, sticky="ns")

        self.my_books_tree.bind('<<TreeviewSelect>>', self.on_my_book_select)
        
        # Add tags for overdue books
        self.my_books_tree.tag_configure('overdue', background='#FFF0F0', foreground='#D00000')

        self.selection_context = 'all_books' # To track what check_out_book button does

    def on_book_select(self, event):
        self.selection_context = 'all_books'
        # Clear selection in the other treeview
        if self.my_books_tree.selection():
            self.my_books_tree.selection_remove(self.my_books_tree.selection())

    def on_my_book_select(self, event):
        self.selection_context = 'my_books'
        # Clear selection in the other treeview
        if self.book_tree.selection():
            self.book_tree.selection_remove(self.book_tree.selection())

    def refresh_data(self):
        user = self.controller.current_user
        if user:
            self.welcome_label.config(text=f"Welcome, {user} (Member)")
            self.view_all_books()
            self.view_my_books()
            
    def view_all_books(self):
        for i in self.book_tree.get_children(): self.book_tree.delete(i)
        self.search_entry.delete(0, 'end')
        
        conn = get_db_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT book_id, title, author, available FROM books WHERE available > 0 ORDER BY title")
        books = cursor.fetchall()
        conn.close()
        
        for book in books:
            self.book_tree.insert('', 'end', values=list(book))
            
    def search_books(self):
        search_term = self.search_entry.get()
        if not search_term:
            self.view_all_books()
            return
            
        for i in self.book_tree.get_children(): self.book_tree.delete(i)
        conn = get_db_conn()
        cursor = conn.cursor()
        query = f"%{search_term}%"
        cursor.execute("SELECT book_id, title, author, available FROM books WHERE (title LIKE ? OR author LIKE ?) AND available > 0 ORDER BY title", (query, query))
        books = cursor.fetchall()
        conn.close()
        
        if not books:
            self.book_tree.insert('', 'end', values=('', 'No books found...', '', ''))
        for book in books:
            self.book_tree.insert('', 'end', values=list(book))

    def view_my_books(self):
        for i in self.my_books_tree.get_children(): self.my_books_tree.delete(i)
        member = self.controller.current_user
        if not member: return
        
        conn = get_db_conn()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT b.book_id, b.title, c.due_date 
            FROM checkouts c
            JOIN books b ON c.book_id = b.book_id
            WHERE c.username = ?
        """, (member,))
        my_books = cursor.fetchall()
        conn.close()
        
        if not my_books:
            self.my_books_tree.insert('', 'end', values=('', 'No books checked out', ''))
            return
            
        today = datetime.date.today()
        for book in my_books:
            due_date = datetime.datetime.strptime(book['due_date'], '%Y-%m-%d').date()
            tag = 'overdue' if due_date < today else ''
            self.my_books_tree.insert('', 'end', values=list(book), tags=(tag,))

    def check_out_book(self):
        if self.selection_context != 'all_books':
            messagebox.showwarning("Checkout Error", "Please select a book from the 'Available Books' list to check out.")
            return
        
        selected_item = self.book_tree.focus()
        if not selected_item:
            messagebox.showerror("Error", "Please select a book from the list to check out.")
            return
            
        item_values = self.book_tree.item(selected_item, 'values')
        book_id = item_values[0]
        member = self.controller.current_user
        
        conn = get_db_conn()
        cursor = conn.cursor()
        
        # Check if user already has this book
        cursor.execute("SELECT * FROM checkouts WHERE username = ? AND book_id = ?", (member, book_id))
        if cursor.fetchone():
            messagebox.showinfo("Checkout Error", "You already have this book checked out.")
            conn.close()
            return

        # Check availability (refetch, just in case)
        cursor.execute("SELECT available, title FROM books WHERE book_id = ?", (book_id,))
        book = cursor.fetchone()
        
        if book and book['available'] > 0:
            # Calculate dates
            checkout_date = datetime.date.today()
            due_date = checkout_date + datetime.timedelta(days=14)
            
            # Add to checkouts
            cursor.execute("INSERT INTO checkouts (username, book_id, checkout_date, due_date) VALUES (?, ?, ?, ?)",
                            (member, book_id, checkout_date.isoformat(), due_date.isoformat()))
            
            # Update available count
            cursor.execute("UPDATE books SET available = available - 1 WHERE book_id = ?", (book_id,))
            
            conn.commit()
            messagebox.showinfo("Success", f"You have checked out {book['title']}! Due: {due_date.isoformat()}")
        else:
            messagebox.showerror("Checkout Error", "Sorry, no copies of that book are available.")
        
        conn.close()
        self.refresh_data()

    def return_book(self):
        if self.selection_context != 'my_books':
            messagebox.showwarning("Return Error", "Please select a book from 'My Checked-Out Books' list to return.")
            return
            
        selected_item = self.my_books_tree.focus()
        if not selected_item:
            messagebox.showerror("Error", "Please select one of your books from the list to return.")
            return
            
        item_values = self.my_books_tree.item(selected_item, 'values')
        book_id = item_values[0]
        member = self.controller.current_user
        
        conn = get_db_conn()
        cursor = conn.cursor()

        # Remove from checkouts
        cursor.execute("DELETE FROM checkouts WHERE username = ? AND book_id = ?", (member, book_id))
        
        # Update available count
        cursor.execute("UPDATE books SET available = available + 1 WHERE book_id = ?", (book_id,))
        
        conn.commit()
        conn.close()
        
        messagebox.showinfo("Success", "Book returned.")
        self.refresh_data()

# --- Librarian Page ---

class LibrarianFrame(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=10)
        self.controller = controller
        
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(2, weight=1) 
        
        self.welcome_label = ttk.Label(self, text="Librarian Dashboard", style='Title.TLabel')
        self.welcome_label.grid(row=0, column=0, columnspan=2, pady=10, padx=5, sticky="w")
        
        # --- Left Panel (Book Management) ---
        book_frame = ttk.Frame(self, padding=20, style='Container.TFrame')
        book_frame.grid(row=1, column=0, rowspan=2, sticky="nsew", padx=10, pady=5)
        book_frame.columnconfigure(0, weight=1)
        book_frame.rowconfigure(2, weight=1)

        ttk.Label(book_frame, text="Book Management", style='Sub.TLabel').grid(row=0, column=0, pady=(0, 10), sticky="w")
        
        book_actions = ttk.Frame(book_frame, style='Card.TFrame')
        book_actions.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        ttk.Button(book_actions, text="Add New Book", command=self.add_new_book, style='Accent.TButton').pack(side="left", padx=5)
        ttk.Button(book_actions, text="Remove Selected Book", command=self.remove_book).pack(side="left", padx=5)
        
        # Book Treeview
        book_tree_frame = ttk.Frame(book_frame)
        book_tree_frame.grid(row=2, column=0, sticky="nsew")
        book_tree_frame.rowconfigure(0, weight=1)
        book_tree_frame.columnconfigure(0, weight=1)

        self.book_cols = ('book_id', 'title', 'author', 'copies', 'available')
        self.book_tree = ttk.Treeview(book_tree_frame, columns=self.book_cols, show='headings', height=15, selectmode='browse')
        
        self.book_tree.heading('book_id', text='ID')
        self.book_tree.column('book_id', width=60, stretch=False)
        self.book_tree.heading('title', text='Title')
        self.book_tree.column('title', width=200)
        self.book_tree.heading('author', text='Author')
        self.book_tree.column('author', width=150)
        self.book_tree.heading('copies', text='Total')
        self.book_tree.column('copies', width=50, anchor='center')
        self.book_tree.heading('available', text='Avail')
        self.book_tree.column('available', width=50, anchor='center')

        self.book_tree.grid(row=0, column=0, sticky="nsew")
        book_scroll = ttk.Scrollbar(book_tree_frame, orient="vertical", command=self.book_tree.yview)
        self.book_tree.configure(yscrollcommand=book_scroll.set)
        book_scroll.grid(row=0, column=1, sticky="ns")

        # --- Right Panel (User Management) ---
        user_frame = ttk.Frame(self, padding=20, style='Container.TFrame')
        user_frame.grid(row=1, column=1, rowspan=2, sticky="nsew", padx=10, pady=5)
        user_frame.columnconfigure(0, weight=1)
        user_frame.rowconfigure(2, weight=1)

        ttk.Label(user_frame, text="Member Management", style='Sub.TLabel').grid(row=0, column=0, pady=(0, 10), sticky="w")

        user_actions = ttk.Frame(user_frame, style='Card.TFrame')
        user_actions.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        ttk.Button(user_actions, text="Add New Member", command=self.add_member, style='Accent.TButton').pack(side="left", padx=5)
        ttk.Button(user_actions, text="Remove Selected Member", command=self.remove_member).pack(side="left", padx=5)

        # User Treeview
        user_tree_frame = ttk.Frame(user_frame)
        user_tree_frame.grid(row=2, column=0, sticky="nsew")
        user_tree_frame.rowconfigure(0, weight=1)
        user_tree_frame.columnconfigure(0, weight=1)
        
        self.user_cols = ('username', 'role')
        self.user_tree = ttk.Treeview(user_tree_frame, columns=self.user_cols, show='headings', height=15, selectmode='browse')

        self.user_tree.heading('username', text='Username')
        self.user_tree.column('username', width=150)
        self.user_tree.heading('role', text='Role')
        self.user_tree.column('role', width=100)
        
        self.user_tree.grid(row=0, column=0, sticky="nsew")
        user_scroll = ttk.Scrollbar(user_tree_frame, orient="vertical", command=self.user_tree.yview)
        self.user_tree.configure(yscrollcommand=user_scroll.set)
        user_scroll.grid(row=0, column=1, sticky="ns")

        # --- Logout Button ---
        ttk.Button(self, text="Logout", command=self.controller.logout).grid(row=3, column=0, columnspan=2, pady=20)


    def refresh_data(self):
        user = self.controller.current_user
        if user:
            self.welcome_label.config(text=f"Welcome, {user} (Librarian)")
            self.view_all_books()
            self.view_all_members()

    # --- Book Functions ---
    def view_all_books(self):
        for i in self.book_tree.get_children(): self.book_tree.delete(i)
        conn = get_db_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT book_id, title, author, total_copies, available FROM books ORDER BY title")
        books = cursor.fetchall()
        conn.close()

        if not books:
            self.book_tree.insert('', 'end', values=('', 'No books in library', '', '', ''))
            return

        for book in books:
            self.book_tree.insert('', 'end', values=list(book))

    def add_new_book(self):
        book_id = simpledialog.askstring("New Book", "Enter a new, unique Book ID (e.g., B1004):")
        if not book_id: return
        
        book_id = book_id.upper()
        
        conn = get_db_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM books WHERE book_id = ?", (book_id,))
        if cursor.fetchone():
            messagebox.showerror("Error", "This Book ID already exists.")
            conn.close()
            return
            
        title = simpledialog.askstring("New Book", "Enter Title:")
        if not title: conn.close(); return
        
        author = simpledialog.askstring("New Book", "Enter Author:")
        if not author: conn.close(); return
        
        try:
            total_copies = simpledialog.askinteger("New Book", "Enter Total Number of Copies:", minvalue=1)
            if not total_copies: conn.close(); return
        except (ValueError, TypeError):
             messagebox.showerror("Error", "Invalid number for copies.")
             conn.close()
             return
            
        cursor.execute("INSERT INTO books (book_id, title, author, total_copies, available) VALUES (?, ?, ?, ?, ?)",
                       (book_id, title, author, total_copies, total_copies))
        conn.commit()
        conn.close()
        messagebox.showinfo("Success", f"Book '{title}' added!")
        self.view_all_books()

    def remove_book(self):
        selected_item = self.book_tree.focus()
        if not selected_item:
            messagebox.showerror("Error", "Please select a book from the list to remove.")
            return

        item_values = self.book_tree.item(selected_item, 'values')
        book_id = item_values[0]

        conn = get_db_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM books WHERE book_id = ?", (book_id,))
        details = cursor.fetchone()

        if details['available'] != details['total_copies']:
            messagebox.showerror("Error", "Cannot remove a book that is currently checked out by a member.")
            conn.close()
            return

        if messagebox.askyesno("Confirm Remove", f"Are you sure you want to permanently remove '{details['title']}'?"):
            cursor.execute("DELETE FROM books WHERE book_id = ?", (book_id,))
            conn.commit()
            messagebox.showinfo("Success", "Book removed.")
        
        conn.close()
        self.view_all_books()

    # --- User Functions ---
    def view_all_members(self):
        for i in self.user_tree.get_children(): self.user_tree.delete(i)
        conn = get_db_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT username, role FROM users WHERE role = 'member' ORDER BY username")
        members = cursor.fetchall()
        conn.close()

        if not members:
            self.user_tree.insert('', 'end', values=('', 'No members in system'))
            return
        for member in members:
            self.user_tree.insert('', 'end', values=list(member))

    def add_member(self):
        username = simpledialog.askstring("New Member", "Enter new member's username:")
        if not username: return
        
        conn = get_db_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        if cursor.fetchone():
            messagebox.showerror("Error", "This username is already taken.")
            conn.close()
            return
        
        password = simpledialog.askstring("New Member", f"Enter password for {username}:")
        if not password: conn.close(); return

        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                       (username, password, 'member'))
        conn.commit()
        conn.close()
        messagebox.showinfo("Success", f"Member '{username}' created.")
        self.view_all_members()

    def remove_member(self):
        selected_item = self.user_tree.focus()
        if not selected_item:
            messagebox.showerror("Error", "Please select a member from the list to remove.")
            return
            
        item_values = self.user_tree.item(selected_item, 'values')
        username = item_values[0]

        conn = get_db_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM checkouts WHERE username = ?", (username,))
        if cursor.fetchone():
            messagebox.showerror("Error", "Cannot remove a member who has books currently checked out.")
            conn.close()
            return
        
        if messagebox.askyesno("Confirm Remove", f"Are you sure you want to permanently remove member '{username}'?"):
            cursor.execute("DELETE FROM users WHERE username = ?", (username,))
            conn.commit()
            messagebox.showinfo("Success", "Member removed.")

        conn.close()
        self.view_all_members()

# --- Main execution ---

if __name__ == "__main__":
    init_db() # Initialize the database and tables
    app = LibraryApp()
    app.mainloop()

