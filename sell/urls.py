from django.urls import path
from .views import *

urlpatterns = [
    
    path('order/create/', OrderCreateView.as_view(), name='order-create'),  # POST для создания заказа
    path('order/payment/<int:id>/', PaymentOrderUpdateView.as_view(), name='order-payment'),  # PUT/PATCH для payment_status
    path('order/status/<int:id>/', OrderStatusUpdateView.as_view(), name='order-status'),  # PUT/PATCH для order_status
    path('sell_product/add_to_cart/', SellProductCreateView.as_view(), name='add-to-cart'),
    path('sell_product/<int:id>/sign/', UpdateSellProductStatusView.as_view(), name='update-sellproduct-sign'),

    # path('order/ven_update/<int:id>/', Order2UpdateView.as_view(), name='order-status'),

    # path('order/<int:id>/', OrderDetailView.as_view(), name='order-detail'),  # GET для получения заказа
    path('orders/buyer/<int:buyer_id>/', OrderByBuyerView.as_view(), name='orders-by-buyer'),
    path('orders/vendor/<int:vendor_id>/', OrderByVendorView.as_view(), name='orders-by-vendor'),
    # path('orders/saved/<int:buyer_id>/', SavedOrdersByBuyerView.as_view(), name='saved-orders-by-buyer'),
    path('orders/<int:id>/', OrderDetailView.as_view(), name='order-detail'),
    path('order/update/<int:id>/', OrderUpdateView.as_view(), name='order-update'),
    path('orders/add-sell-product/', AddSellProductToOrderView.as_view(), name='add-sell-product-to-order'),

    path('sell-product/<int:id>/quantity/', SellProductQuantityUpdateView.as_view(), name='sell-product-update-quantity'),
    path('sell-product/<int:id>/return/', SellProductReturnUpdateView.as_view(), name='sell-product-update-return'),
    path('sell_product/<int:buyer_id>/cart/', SellProductCartByBuyerView.as_view(), name='sell-product-cart'),
    path('sell_product/<int:buyer_id>/confirmed/', SellProductConfirmedByBuyerView.as_view(), name='sell-product-confirmed'),
    path('sell_product/delete/<int:id>/', DeleteSellProductView.as_view(), name='sellproduct-delete'),
    ###############
    path('buh_orders/report/', OrderReportView.as_view(), name='order-report'),
    path('buh_orders/stats/weekly/', WeeklyStatsView.as_view(), name='weekly-stats'),
    path('buh_orders/stats/compare/', CompareStatsView.as_view(), name='compare-stats'),
    path('buh_orders/returns/', ReturnOrdersView.as_view(), name='return-orders'),
    ###############
    path('operator_routesheet/create/', RouteSheetCreateView.as_view(), name='routesheet-create'),
    path('routesheet/<int:pk>/assign-employee/', RouteSheetAssignEmployeeView.as_view(), name='routesheet-assign-employee'),
    path('routesheet/<int:pk>/assign-orders/', RouteSheetAssignOrdersView.as_view(), name='routesheet-assign-orders'),
    path('routesheet/<int:pk>/', RouteSheetDetailView.as_view(), name='routesheet-detail'),
    path('routesheet/vendor/<int:vendor_id>/', RouteSheetByVendorView.as_view(), name='routesheet-by-vendor'),
    path('courier-routesheet/employee/<uuid:employee_id>/', RouteSheetByEmployeeView.as_view(), name='routesheet-by-employee'),
    path('warehouse/routesheets/<int:vendor_id>/', RouteSheetListForWarehouseView.as_view(), name='warehouse-routesheets'),
    path('warehouse/routesheets/summary/<int:courier_car_id>/', RouteSheetProductSummaryView.as_view(), name='routesheet-summary'),
    path('warehouse/routesheets/<int:pk>/set-redy/', RouteSheetRedyUpdateView.as_view(), name='routesheet-set-redy'),
    path('invoices/', InvoiceListAPIView.as_view(), name='invoice-list'),
    #################

    # path('doc_downloads/', DocDownloadCreateView.as_view(), name='doc-download-create'),
    # path('doc_downloads/<int:vendor_id>/', DocDownloadByVendorView.as_view(), name='doc-download-by-vendor'),
    # path('doc_sign/vendor/create/', VendorDocCreateView.as_view(), name='doc-create'),
    # path('doc_sign/vendor/<int:vendor_id>/', VendorDocDetailView.as_view(), name='doc-by-vendor'),
    # path('doc_sign/buyer/<int:id>/', BuyerDocUpdateView.as_view(), name='doc-by-buyer'),
    # path('doc_sigex/<int:id>/update_sigex/', UpdateSigexView.as_view(), name='update-sigex'),
    # path('all_doc/vendor/<int:vendor_id>/', VendorDocsListView.as_view(), name='all-doc-by-vendor'),
    # path('all_doc/buyer/<int:buyer_id>/', BuyerDocsListView.as_view(), name='all-doc-by-buyer'),
    # path('doc_sign/<int:id>/', DocDetailView.as_view(), name='doc-detail'),

]