# Hướng dẫn sử dụng Google Maps

## Cấu hình Google Maps API

Để hiển thị bản đồ hồ câu, bạn cần:

1. **Tạo Google Cloud Project**
   - Vào https://console.cloud.google.com/
   - Tạo một project mới

2. **Kích hoạt Google Maps API**
   - Vào "APIs & Services"
   - Click "Enable APIs and Services"
   - Tìm "Maps JavaScript API"
   - Click "Enable"

3. **Tạo API Key**
   - Vào "Credentials"
   - Click "Create Credentials" > "API Key"
   - Copy API Key

4. **Cập nhật trong templates**
   - Mở file `templates/main/pond_detail.html`
   - Tìm dòng: `key=YOUR_GOOGLE_MAPS_API_KEY`
   - Thay thế `YOUR_GOOGLE_MAPS_API_KEY` bằng API Key của bạn

## Tính năng đánh giá

### Cho khách hàng
- Truy cập trang chi tiết hồ câu
- Click nút "Viết đánh giá"
- Chọn số sao (1-5) và nhập bình luận
- Đánh giá sẽ chờ phê duyệt

### Cho chủ hồ câu
- Truy cập "Quản lý đánh giá"
- Xem tất cả đánh giá cho hồ của bạn
- Phê duyệt (hiển thị công khai)
- Từ chối (ẩn đánh giá)
- Xóa (xóa hoàn toàn)

### Cho admin
- Truy cập "Quản lý đánh giá" (trong Admin panel)
- Phê duyệt hoặc từ chối đánh giá trên hệ thống
- Xóa các đánh giá không phù hợp
- Xem biểu đồ doanh thu theo hồ câu

## Biểu đồ doanh thu

Admin dashboard hiện thị biểu đồ tròn (Doughnut Chart) thống kê doanh thu của từng hồ câu, giúp theo dõi khoảng doanh thu của mỗi hồ.

