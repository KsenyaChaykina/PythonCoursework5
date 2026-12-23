#Последний образ Nginx
FROM nginx:latest
#FROM nginx:1.27-alpine

#Удаляет стандартный файл конфигурации виртуального хоста
RUN rm /etc/nginx/conf.d/default.conf

#Копирует мой файл nginx из локальной папки сборки внутрь контейнера поверх главного Nginx
COPY nginx.conf /etc/nginx/nginx.conf