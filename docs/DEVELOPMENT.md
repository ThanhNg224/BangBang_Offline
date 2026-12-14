# Thiết lập môi trường phát triển

Cài Python **3.10 trở lên** để chạy công cụ thiết lập. Từ thư mục gốc của kho Git, chạy:

```sh
python tools/setup_assets.py
```

Trên Windows, có thể dùng trình khởi chạy Python:

```powershell
py -3 tools/setup_assets.py
```

Công cụ đọc `release-assets.json` ở thư mục gốc, tải các gói phát hành về bộ nhớ đệm `.dist/` và đối chiếu kích thước cùng mã SHA-256 trước khi giải nén. Công cụ chỉ cài các tệp cần thiết từ gói phát hành và giữ nguyên cơ sở dữ liệu `data/bangbang.sqlite3` nếu tệp này đã có.

Nếu đã tải các ZIP, dùng thư mục chứa chúng để thiết lập mà không cần tải lại:

```sh
python tools/setup_assets.py --archive-dir "<thư mục chứa ZIP>"
```

Sau khi thiết lập, mở `Choi_Ngay.bat` trên Windows 10/11 x64. Launcher dùng Python đi kèm trong `runtime/python/`. Xem [hướng dẫn chơi](PLAY.md) để đăng nhập và giữ dữ liệu.
