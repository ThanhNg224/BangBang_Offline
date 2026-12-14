# Đóng gói và phát hành

Chuẩn bị một thư mục cài đặt đầy đủ và một thư mục đầu ra trống hoặc chưa tồn tại. Dùng dữ liệu mẫu đã chuẩn bị để phát hành. Từ thư mục gốc của kho Git, chạy:

```sh
python3 tools/package_release.py --source "<thư mục cài đặt đầy đủ>" --output "<thư mục đầu ra>"
```

Công cụ tạo năm tệp:

- `BangBang-Windows.zip`
- `BangBang-Assets-Legacy.zip`
- `BangBang-Assets-HTML5.zip`
- `release-assets.json`
- `SHA256SUMS.txt`

Kiểm tra nội dung các gói, đối chiếu SHA-256 với `SHA256SUMS.txt` và xác nhận kích thước cùng SHA-256 của mỗi ZIP khớp với `release-assets.json`. Mỗi ZIP phải nhỏ hơn **2 GiB**. Giải nén cả ba ZIP vào cùng một thư mục trống để kiểm tra cấu trúc cài đặt theo [hướng dẫn chơi](PLAY.md).

Chép `release-assets.json` vừa tạo vào thư mục gốc của kho Git mã nguồn trước khi tạo tag. Kiểm tra các thay đổi và tạo tag `v1.0.0-portable` trên commit mã nguồn đã tinh gọn có tệp manifest này. Tạo GitHub Release từ tag đó và đính kèm đủ năm tệp trong thư mục đầu ra. Kiểm tra tên tệp đính kèm và đường dẫn tải mà `release-assets.json` sử dụng trước khi công bố.
