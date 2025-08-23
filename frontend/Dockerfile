# 使用Node.js 16作为基础镜像
FROM node:16-alpine

# 设置工作目录
WORKDIR /app

# 复制package.json和package-lock.json并安装依赖
COPY package*.json ./
RUN npm install

# 复制项目代码
COPY . .

# 暴露端口
EXPOSE 3000

# 启动应用
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]