import { MongoClient } from 'mongodb';
import bcrypt from 'bcryptjs';
import jwt from 'jsonwebtoken';
import { v4 as uuidv4 } from 'uuid';
import { NextResponse } from 'next/server';

// MongoDB Connection
let client;
let db;

async function connectDB() {
  if (!client) {
    client = new MongoClient(process.env.MONGO_URL);
    await client.connect();
    db = client.db(process.env.DB_NAME || 'crm_system');
  }
  return db;
}

// JWT Secret
const JWT_SECRET = process.env.JWT_SECRET || 'your-secret-key-change-in-production';

// Auth Middleware
async function verifyToken(request) {
  try {
    const token = request.cookies.get('auth-token')?.value;
    if (!token) {
      return null;
    }
    const decoded = jwt.verify(token, JWT_SECRET);
    return decoded;
  } catch (error) {
    return null;
  }
}

// CORS Headers
function setCORSHeaders(response) {
  response.headers.set('Access-Control-Allow-Origin', '*');
  response.headers.set('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS');
  response.headers.set('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  return response;
}

// Main Route Handler
export async function GET(request, { params }) {
  const path = params?.path?.join('/') || '';
  const url = new URL(request.url);
  const searchParams = url.searchParams;

  try {
    const db = await connectDB();

    // Handle different routes
    if (path === 'auth/me') {
      const user = await verifyToken(request);
      if (!user) {
        return setCORSHeaders(NextResponse.json({ error: 'Unauthorized' }, { status: 401 }));
      }
      const userDoc = await db.collection('users').findOne({ id: user.userId }, { projection: { password: 0 } });
      return setCORSHeaders(NextResponse.json({ user: userDoc }));
    }

    if (path === 'customers') {
      const user = await verifyToken(request);
      if (!user) {
        return setCORSHeaders(NextResponse.json({ error: 'Unauthorized' }, { status: 401 }));
      }
      
      const page = parseInt(searchParams.get('page') || '1');
      const limit = parseInt(searchParams.get('limit') || '10');
      const search = searchParams.get('search') || '';
      
      const query = search ? {
        $or: [
          { name: { $regex: search, $options: 'i' } },
          { email: { $regex: search, $options: 'i' } }
        ]
      } : {};
      
      const customers = await db.collection('customers')
        .find(query)
        .sort({ createdAt: -1 })
        .skip((page - 1) * limit)
        .limit(limit)
        .toArray();
      
      const total = await db.collection('customers').countDocuments(query);
      
      return setCORSHeaders(NextResponse.json({ 
        customers, 
        pagination: { page, limit, total, pages: Math.ceil(total / limit) }
      }));
    }

    if (path === 'products') {
      const user = await verifyToken(request);
      if (!user) {
        return setCORSHeaders(NextResponse.json({ error: 'Unauthorized' }, { status: 401 }));
      }
      
      const page = parseInt(searchParams.get('page') || '1');
      const limit = parseInt(searchParams.get('limit') || '10');
      const search = searchParams.get('search') || '';
      
      const query = search ? {
        $or: [
          { name: { $regex: search, $options: 'i' } },
          { sku: { $regex: search, $options: 'i' } }
        ]
      } : {};
      
      const products = await db.collection('products')
        .find(query)
        .sort({ createdAt: -1 })
        .skip((page - 1) * limit)
        .limit(limit)
        .toArray();
      
      const total = await db.collection('products').countDocuments(query);
      
      return setCORSHeaders(NextResponse.json({ 
        products, 
        pagination: { page, limit, total, pages: Math.ceil(total / limit) }
      }));
    }

    if (path === 'invoices') {
      const user = await verifyToken(request);
      if (!user) {
        return setCORSHeaders(NextResponse.json({ error: 'Unauthorized' }, { status: 401 }));
      }
      
      const page = parseInt(searchParams.get('page') || '1');
      const limit = parseInt(searchParams.get('limit') || '10');
      const status = searchParams.get('status') || '';
      
      const query = status ? { status } : {};
      
      const invoices = await db.collection('invoices')
        .aggregate([
          { $match: query },
          {
            $lookup: {
              from: 'customers',
              localField: 'customerId',
              foreignField: 'id',
              as: 'customer'
            }
          },
          { $unwind: '$customer' },
          { $sort: { createdAt: -1 } },
          { $skip: (page - 1) * limit },
          { $limit: limit }
        ])
        .toArray();
      
      const total = await db.collection('invoices').countDocuments(query);
      
      return setCORSHeaders(NextResponse.json({ 
        invoices, 
        pagination: { page, limit, total, pages: Math.ceil(total / limit) }
      }));
    }

    if (path.startsWith('invoices/') && path.includes('/pdf')) {
      const invoiceId = path.split('/')[1];
      const user = await verifyToken(request);
      if (!user) {
        return setCORSHeaders(NextResponse.json({ error: 'Unauthorized' }, { status: 401 }));
      }
      
      const invoice = await db.collection('invoices').aggregate([
        { $match: { id: invoiceId } },
        {
          $lookup: {
            from: 'customers',
            localField: 'customerId',
            foreignField: 'id',
            as: 'customer'
          }
        },
        { $unwind: '$customer' }
      ]).toArray();
      
      if (!invoice.length) {
        return setCORSHeaders(NextResponse.json({ error: 'Invoice not found' }, { status: 404 }));
      }
      
      return setCORSHeaders(NextResponse.json({ invoice: invoice[0] }));
    }

    if (path === 'dashboard/stats') {
      const user = await verifyToken(request);
      if (!user) {
        return setCORSHeaders(NextResponse.json({ error: 'Unauthorized' }, { status: 401 }));
      }
      
      const [customerCount, productCount, invoiceStats, recentInvoices] = await Promise.all([
        db.collection('customers').countDocuments(),
        db.collection('products').countDocuments(),
        db.collection('invoices').aggregate([
          {
            $group: {
              _id: null,
              totalInvoices: { $sum: 1 },
              totalRevenue: { $sum: '$total' },
              pendingRevenue: {
                $sum: {
                  $cond: [{ $eq: ['$status', 'PENDING'] }, '$total', 0]
                }
              }
            }
          }
        ]).toArray(),
        db.collection('invoices').aggregate([
          {
            $lookup: {
              from: 'customers',
              localField: 'customerId',
              foreignField: 'id',
              as: 'customer'
            }
          },
          { $unwind: '$customer' },
          { $sort: { createdAt: -1 } },
          { $limit: 5 }
        ]).toArray()
      ]);
      
      const stats = invoiceStats[0] || { totalInvoices: 0, totalRevenue: 0, pendingRevenue: 0 };
      
      return setCORSHeaders(NextResponse.json({
        customerCount,
        productCount,
        ...stats,
        recentInvoices
      }));
    }

    return setCORSHeaders(NextResponse.json({ error: 'Route not found' }, { status: 404 }));
  } catch (error) {
    console.error('GET Error:', error);
    return setCORSHeaders(NextResponse.json({ error: 'Internal server error' }, { status: 500 }));
  }
}

export async function POST(request, { params }) {
  const path = params?.path?.join('/') || '';
  
  try {
    const body = await request.json();
    const db = await connectDB();

    if (path === 'auth/login') {
      const { email, password } = body;
      
      if (!email || !password) {
        return setCORSHeaders(NextResponse.json({ error: 'Email and password required' }, { status: 400 }));
      }
      
      const user = await db.collection('users').findOne({ email });
      if (!user) {
        return setCORSHeaders(NextResponse.json({ error: 'Invalid credentials' }, { status: 401 }));
      }
      
      const isValidPassword = await bcrypt.compare(password, user.password);
      if (!isValidPassword) {
        return setCORSHeaders(NextResponse.json({ error: 'Invalid credentials' }, { status: 401 }));
      }
      
      const token = jwt.sign({ userId: user.id, email: user.email }, JWT_SECRET, { expiresIn: '24h' });
      
      const response = setCORSHeaders(NextResponse.json({ 
        message: 'Login successful', 
        user: { id: user.id, email: user.email, name: user.name, role: user.role }
      }));
      
      response.cookies.set('auth-token', token, {
        httpOnly: true,
        secure: process.env.NODE_ENV === 'production',
        sameSite: 'strict',
        maxAge: 86400
      });
      
      return response;
    }

    if (path === 'auth/register') {
      const { name, email, password, role = 'STAFF' } = body;
      
      if (!name || !email || !password) {
        return setCORSHeaders(NextResponse.json({ error: 'Name, email and password required' }, { status: 400 }));
      }
      
      const existingUser = await db.collection('users').findOne({ email });
      if (existingUser) {
        return setCORSHeaders(NextResponse.json({ error: 'User already exists' }, { status: 400 }));
      }
      
      const hashedPassword = await bcrypt.hash(password, 10);
      const user = {
        id: uuidv4(),
        name,
        email,
        password: hashedPassword,
        role,
        createdAt: new Date()
      };
      
      await db.collection('users').insertOne(user);
      
      return setCORSHeaders(NextResponse.json({ message: 'User created successfully' }));
    }

    if (path === 'customers') {
      const user = await verifyToken(request);
      if (!user) {
        return setCORSHeaders(NextResponse.json({ error: 'Unauthorized' }, { status: 401 }));
      }
      
      const { name, email, phone, address, taxNo } = body;
      
      if (!name || !email) {
        return setCORSHeaders(NextResponse.json({ error: 'Name and email required' }, { status: 400 }));
      }
      
      const customer = {
        id: uuidv4(),
        name,
        email,
        phone: phone || '',
        address: address || '',
        taxNo: taxNo || '',
        createdAt: new Date()
      };
      
      await db.collection('customers').insertOne(customer);
      
      return setCORSHeaders(NextResponse.json({ message: 'Customer created successfully', customer }));
    }

    if (path === 'products') {
      const user = await verifyToken(request);
      if (!user) {
        return setCORSHeaders(NextResponse.json({ error: 'Unauthorized' }, { status: 401 }));
      }
      
      const { name, sku, price, stock, taxRate, description } = body;
      
      if (!name || !sku || price === undefined) {
        return setCORSHeaders(NextResponse.json({ error: 'Name, SKU and price required' }, { status: 400 }));
      }
      
      const existingSku = await db.collection('products').findOne({ sku });
      if (existingSku) {
        return setCORSHeaders(NextResponse.json({ error: 'SKU already exists' }, { status: 400 }));
      }
      
      const product = {
        id: uuidv4(),
        name,
        sku,
        price: parseFloat(price),
        stock: parseInt(stock) || 0,
        taxRate: parseFloat(taxRate) || 0,
        description: description || '',
        createdAt: new Date()
      };
      
      await db.collection('products').insertOne(product);
      
      return setCORSHeaders(NextResponse.json({ message: 'Product created successfully', product }));
    }

    if (path === 'invoices') {
      const user = await verifyToken(request);
      if (!user) {
        return setCORSHeaders(NextResponse.json({ error: 'Unauthorized' }, { status: 401 }));
      }
      
      const { customerId, items, notes } = body;
      
      if (!customerId || !items || !items.length) {
        return setCORSHeaders(NextResponse.json({ error: 'Customer and items required' }, { status: 400 }));
      }
      
      // Get next invoice number
      const lastInvoice = await db.collection('invoices').findOne(
        {},
        { sort: { invoiceNumber: -1 } }
      );
      const invoiceNumber = lastInvoice ? lastInvoice.invoiceNumber + 1 : 1000;
      
      // Calculate totals
      let subtotal = 0;
      const processedItems = [];
      
      for (const item of items) {
        const product = await db.collection('products').findOne({ id: item.productId });
        if (!product) {
          return setCORSHeaders(NextResponse.json({ error: `Product not found: ${item.productId}` }, { status: 400 }));
        }
        
        const quantity = parseInt(item.quantity);
        const price = parseFloat(item.price || product.price);
        const total = quantity * price;
        
        processedItems.push({
          productId: product.id,
          productName: product.name,
          quantity,
          price,
          total
        });
        
        subtotal += total;
      }
      
      const tax = subtotal * 0.1; // 10% tax
      const total = subtotal + tax;
      
      const invoice = {
        id: uuidv4(),
        invoiceNumber,
        customerId,
        items: processedItems,
        subtotal,
        tax,
        total,
        status: 'PENDING',
        notes: notes || '',
        createdAt: new Date(),
        dueDate: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000) // 30 days from now
      };
      
      await db.collection('invoices').insertOne(invoice);
      
      return setCORSHeaders(NextResponse.json({ message: 'Invoice created successfully', invoice }));
    }

    if (path === 'payments') {
      const user = await verifyToken(request);
      if (!user) {
        return setCORSHeaders(NextResponse.json({ error: 'Unauthorized' }, { status: 401 }));
      }
      
      const { invoiceId, amount, method, notes } = body;
      
      if (!invoiceId || !amount || !method) {
        return setCORSHeaders(NextResponse.json({ error: 'Invoice ID, amount and method required' }, { status: 400 }));
      }
      
      const invoice = await db.collection('invoices').findOne({ id: invoiceId });
      if (!invoice) {
        return setCORSHeaders(NextResponse.json({ error: 'Invoice not found' }, { status: 404 }));
      }
      
      const payment = {
        id: uuidv4(),
        invoiceId,
        amount: parseFloat(amount),
        method,
        notes: notes || '',
        createdAt: new Date()
      };
      
      await db.collection('payments').insertOne(payment);
      
      // Update invoice status if fully paid
      const totalPayments = await db.collection('payments')
        .aggregate([
          { $match: { invoiceId } },
          { $group: { _id: null, total: { $sum: '$amount' } } }
        ])
        .toArray();
      
      const paidAmount = totalPayments[0]?.total || 0;
      if (paidAmount >= invoice.total) {
        await db.collection('invoices').updateOne(
          { id: invoiceId },
          { $set: { status: 'PAID' } }
        );
      }
      
      return setCORSHeaders(NextResponse.json({ message: 'Payment recorded successfully', payment }));
    }

    return setCORSHeaders(NextResponse.json({ error: 'Route not found' }, { status: 404 }));
  } catch (error) {
    console.error('POST Error:', error);
    return setCORSHeaders(NextResponse.json({ error: 'Internal server error' }, { status: 500 }));
  }
}

export async function PUT(request, { params }) {
  const path = params?.path?.join('/') || '';
  
  try {
    const body = await request.json();
    const db = await connectDB();
    const user = await verifyToken(request);
    
    if (!user) {
      return setCORSHeaders(NextResponse.json({ error: 'Unauthorized' }, { status: 401 }));
    }

    if (path.startsWith('customers/')) {
      const customerId = path.split('/')[1];
      const { name, email, phone, address, taxNo } = body;
      
      if (!name || !email) {
        return setCORSHeaders(NextResponse.json({ error: 'Name and email required' }, { status: 400 }));
      }
      
      const result = await db.collection('customers').updateOne(
        { id: customerId },
        { 
          $set: { 
            name, 
            email, 
            phone: phone || '', 
            address: address || '', 
            taxNo: taxNo || '',
            updatedAt: new Date()
          } 
        }
      );
      
      if (result.matchedCount === 0) {
        return setCORSHeaders(NextResponse.json({ error: 'Customer not found' }, { status: 404 }));
      }
      
      return setCORSHeaders(NextResponse.json({ message: 'Customer updated successfully' }));
    }

    if (path.startsWith('products/')) {
      const productId = path.split('/')[1];
      const { name, sku, price, stock, taxRate, description } = body;
      
      if (!name || !sku || price === undefined) {
        return setCORSHeaders(NextResponse.json({ error: 'Name, SKU and price required' }, { status: 400 }));
      }
      
      const result = await db.collection('products').updateOne(
        { id: productId },
        { 
          $set: { 
            name,
            sku,
            price: parseFloat(price),
            stock: parseInt(stock) || 0,
            taxRate: parseFloat(taxRate) || 0,
            description: description || '',
            updatedAt: new Date()
          } 
        }
      );
      
      if (result.matchedCount === 0) {
        return setCORSHeaders(NextResponse.json({ error: 'Product not found' }, { status: 404 }));
      }
      
      return setCORSHeaders(NextResponse.json({ message: 'Product updated successfully' }));
    }

    if (path.startsWith('invoices/')) {
      const invoiceId = path.split('/')[1];
      
      if (path.endsWith('/status')) {
        const { status } = body;
        
        if (!['PENDING', 'PAID', 'OVERDUE', 'CANCELLED'].includes(status)) {
          return setCORSHeaders(NextResponse.json({ error: 'Invalid status' }, { status: 400 }));
        }
        
        const result = await db.collection('invoices').updateOne(
          { id: invoiceId },
          { $set: { status, updatedAt: new Date() } }
        );
        
        if (result.matchedCount === 0) {
          return setCORSHeaders(NextResponse.json({ error: 'Invoice not found' }, { status: 404 }));
        }
        
        return setCORSHeaders(NextResponse.json({ message: 'Invoice status updated successfully' }));
      }
    }

    return setCORSHeaders(NextResponse.json({ error: 'Route not found' }, { status: 404 }));
  } catch (error) {
    console.error('PUT Error:', error);
    return setCORSHeaders(NextResponse.json({ error: 'Internal server error' }, { status: 500 }));
  }
}

export async function DELETE(request, { params }) {
  const path = params?.path?.join('/') || '';
  
  try {
    const db = await connectDB();
    const user = await verifyToken(request);
    
    if (!user) {
      return setCORSHeaders(NextResponse.json({ error: 'Unauthorized' }, { status: 401 }));
    }

    if (path.startsWith('customers/')) {
      const customerId = path.split('/')[1];
      
      const result = await db.collection('customers').deleteOne({ id: customerId });
      
      if (result.deletedCount === 0) {
        return setCORSHeaders(NextResponse.json({ error: 'Customer not found' }, { status: 404 }));
      }
      
      return setCORSHeaders(NextResponse.json({ message: 'Customer deleted successfully' }));
    }

    if (path.startsWith('products/')) {
      const productId = path.split('/')[1];
      
      const result = await db.collection('products').deleteOne({ id: productId });
      
      if (result.deletedCount === 0) {
        return setCORSHeaders(NextResponse.json({ error: 'Product not found' }, { status: 404 }));
      }
      
      return setCORSHeaders(NextResponse.json({ message: 'Product deleted successfully' }));
    }

    return setCORSHeaders(NextResponse.json({ error: 'Route not found' }, { status: 404 }));
  } catch (error) {
    console.error('DELETE Error:', error);
    return setCORSHeaders(NextResponse.json({ error: 'Internal server error' }, { status: 500 }));
  }
}

export async function OPTIONS() {
  return setCORSHeaders(new NextResponse(null, { status: 200 }));
}